"""Pruebas de las reglas de calidad de la TRM.

Uso:  python -m pytest
"""

import csv
from datetime import date
from pathlib import Path

import duckdb
import pytest

from transformar_trm import transformar

# Datos inventados: 8 TRM que cubren del 1 al 10 de marzo de 2026, sin errores.
# Cada fila es (valor, vigenciadesde, vigenciahasta).
FILAS_BUENAS = [
    ("4000.10", "2026-03-01", "2026-03-02"),
    ("4010.20", "2026-03-03", "2026-03-03"),
    ("4005.30", "2026-03-04", "2026-03-04"),
    ("4020.40", "2026-03-05", "2026-03-05"),
    ("4030.50", "2026-03-06", "2026-03-06"),
    ("4025.60", "2026-03-07", "2026-03-08"),
    ("4040.70", "2026-03-09", "2026-03-09"),
    ("4050.80", "2026-03-10", "2026-03-10"),
]
HOY = date(2026, 3, 10)


def ejecutar(carpeta: Path, filas: list[tuple], hoy: date = HOY) -> dict:
    """Escribe las filas en un CSV como el de datos.gov.co y ejecuta transformar."""
    crudo = carpeta / "trm.csv"
    with open(crudo, "w", encoding="utf-8", newline="") as archivo:
        escritor = csv.writer(archivo, quoting=csv.QUOTE_ALL)
        escritor.writerow(["valor", "unidad", "vigenciadesde", "vigenciahasta"])
        for valor, desde, hasta in filas:
            escritor.writerow([valor, "COP", f"{desde}T00:00:00.000", f"{hasta}T00:00:00.000"])
    return transformar(crudo, carpeta / "trm.parquet", hoy)



def test_datos_buenos_se_guardan_completos(tmp_path):
    resumen = ejecutar(tmp_path, FILAS_BUENAS)

    assert resumen == {"filas": 8, "repetidas": 0, "descartadas": 0}
    guardadas = duckdb.read_parquet(str(tmp_path / "trm.parquet"))
    assert len(guardadas) == 8


def test_datos_atrasados_detienen_y_no_guardan(tmp_path):
    with pytest.raises(ValueError, match="atrasados"):
        ejecutar(tmp_path, FILAS_BUENAS, hoy=date(2026, 3, 11))

    assert not (tmp_path / "trm.parquet").exists()



def test_fila_repetida_se_guarda_una_vez(tmp_path):
    filas = FILAS_BUENAS + [FILAS_BUENAS[0]]  # la primera fila, dos veces

    resumen = ejecutar(tmp_path, filas)

    assert resumen == {"filas": 8, "repetidas": 1, "descartadas": 0}
    guardadas = duckdb.read_parquet(str(tmp_path / "trm.parquet"))
    assert len(guardadas) == 8


def test_valor_vacio_se_descarta(tmp_path):
    filas = [("", "2026-03-01", "2026-03-02")] + FILAS_BUENAS[1:]  # la primera, sin valor

    resumen = ejecutar(tmp_path, filas)

    assert resumen == {"filas": 7, "repetidas": 0, "descartadas": 1}
    guardadas = duckdb.read_parquet(str(tmp_path / "trm.parquet"))
    assert len(guardadas) == 7


def test_dia_faltante_detiene(tmp_path):
    filas = FILAS_BUENAS[:3] + FILAS_BUENAS[4:]  # todas menos la del 5 de marzo

    with pytest.raises(ValueError, match="Faltan días"):
        ejecutar(tmp_path, filas)


def test_demasiadas_filas_invalidas_detienen(tmp_path):
    filas = [("-1", desde, hasta) for _, desde, hasta in FILAS_BUENAS]  # 8 negativos

    with pytest.raises(ValueError, match="Demasiadas filas inválidas"):
        ejecutar(tmp_path, filas)


def test_misma_fecha_con_dos_valores_detiene(tmp_path):
    filas = FILAS_BUENAS + [("9999", "2026-03-01", "2026-03-02")]  # la primera fecha, dos valores

    with pytest.raises(ValueError, match="fechas con valores distintos"):
        ejecutar(tmp_path, filas)