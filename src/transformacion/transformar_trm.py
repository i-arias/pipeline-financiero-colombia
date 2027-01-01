"""Transforma la TRM: revisa su calidad y la guarda en Parquet (capa processed)."""

from datetime import date
from pathlib import Path

import duckdb

ARCHIVO_CRUDO = Path("data/trm.csv")
ARCHIVO_LIMPIO = Path("data/processed/trm/trm.parquet")

# Si hay más filas inválidas que estas, el problema es de la fuente: mejor detenerse.
MAXIMO_DESCARTES = 5


def contar(conexion: duckdb.DuckDBPyConnection, consulta: str) -> int:
    """Ejecuta una consulta que devuelve un solo número y lo entrega como int."""
    return conexion.execute(consulta).fetchone()[0]


def cargar_trm(conexion: duckdb.DuckDBPyConnection, ruta: Path) -> None:
    """Carga el CSV crudo en la tabla trm_cruda, con las vigencias como fechas."""
    conexion.execute(
        """
        CREATE TABLE trm_cruda AS
        SELECT valor,
               unidad,
               CAST(vigenciadesde AS DATE) AS vigenciadesde,
               CAST(vigenciahasta AS DATE) AS vigenciahasta
        FROM read_csv(?, types = {'valor': 'DOUBLE', 'unidad': 'VARCHAR',
                                  'vigenciadesde': 'TIMESTAMP',
                                  'vigenciahasta': 'TIMESTAMP'})
        """,
        [str(ruta)],
    )


def revisar_frescura(conexion: duckdb.DuckDBPyConnection, hoy: date) -> None:
    """Regla 1: detiene el proceso si la última TRM ya no está vigente."""
    ultima = conexion.execute(
        """
        SELECT MAX(vigenciahasta)
        FROM trm_cruda
        """
    ).fetchone()[0]

    if ultima < hoy:
        raise ValueError(f"Datos atrasados: la última TRM rige hasta {ultima}")


def quitar_repetidas(conexion: duckdb.DuckDBPyConnection) -> int:
    """Regla 2: crea la tabla trm sin filas idénticas y dice cuántas quitó."""
    conexion.execute("CREATE TABLE trm AS SELECT DISTINCT * FROM trm_cruda")
    return contar(conexion, "SELECT COUNT(*) FROM trm_cruda") - contar(
        conexion, "SELECT COUNT(*) FROM trm"
    )


def revisar_unicidad(conexion: duckdb.DuckDBPyConnection) -> None:
    """Regla 3: detiene el proceso si una fecha tiene dos valores distintos."""

    repetidas = conexion.execute(
        """
        SELECT vigenciadesde, COUNT(*) AS veces
        FROM trm
        GROUP BY vigenciadesde
        HAVING COUNT(*) > 1
        ORDER BY vigenciadesde;
        """
    ).fetchall()

    if repetidas:
        raise ValueError(f"Se encontraron {len(repetidas)} fechas con valores distintos")


def revisar_continuidad(conexion: duckdb.DuckDBPyConnection) -> None:
    """Regla 4: detiene el proceso si falta algún día o una vigencia está al revés."""
    al_reves = contar(
        conexion, "SELECT COUNT(*) FROM trm WHERE vigenciahasta < vigenciadesde"
    )
    if al_reves > 0:
        raise ValueError(f"Hay {al_reves} vigencias que terminan antes de empezar")

    dias_cubiertos, dias_calendario = conexion.execute(
        """
        SELECT SUM(DATE_DIFF('day', vigenciadesde, vigenciahasta) + 1) AS dias_cubiertos,
            DATE_DIFF('day', MIN(vigenciadesde), MAX(vigenciahasta)) + 1 AS dias_calendario
        FROM trm;

        """
    ).fetchone()

    if dias_cubiertos != dias_calendario:
        raise ValueError(f"Faltan días: {dias_calendario - dias_cubiertos} días no están cubiertos")


def descartar_invalidas(conexion: duckdb.DuckDBPyConnection) -> int:
    """Regla 5: borra las filas sin un valor útil y dice cuántas fueron."""
   
    condicion = "valor IS NULL OR valor <= 0"
    invalidas = contar(conexion, f"SELECT COUNT(*) FROM trm WHERE {condicion}")

    if invalidas > MAXIMO_DESCARTES:
        raise ValueError(f"Demasiadas filas inválidas: {invalidas} > {MAXIMO_DESCARTES}")

    conexion.execute(f"DELETE FROM trm WHERE {condicion}")
    return invalidas


def guardar_parquet(conexion: duckdb.DuckDBPyConnection, ruta: Path) -> None:
    """Guarda la tabla trm, ordenada por fecha, en un archivo Parquet."""
    ruta.parent.mkdir(parents=True, exist_ok=True)
    conexion.sql("SELECT * FROM trm ORDER BY vigenciadesde").write_parquet(str(ruta))


def transformar(crudo: Path, limpio: Path, hoy: date) -> dict:
    """Aplica las reglas en orden y guarda el resultado. Devuelve un resumen."""
    conexion = duckdb.connect()
    cargar_trm(conexion, crudo)

    revisar_frescura(conexion, hoy)
    repetidas = quitar_repetidas(conexion)
    revisar_unicidad(conexion)
    revisar_continuidad(conexion)
    descartadas = descartar_invalidas(conexion)

    guardar_parquet(conexion, limpio)
    return {
        "filas": contar(conexion, "SELECT COUNT(*) FROM trm"),
        "repetidas": repetidas,
        "descartadas": descartadas,
    }


if __name__ == "__main__":
    # Uso: python src/transformacion/transformar_trm.py
    print(transformar(ARCHIVO_CRUDO, ARCHIVO_LIMPIO, date.today()))
    print(f"CSV:     {ARCHIVO_CRUDO.stat().st_size:,} bytes")
    print(f"Parquet: {ARCHIVO_LIMPIO.stat().st_size:,} bytes")
