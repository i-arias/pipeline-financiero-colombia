"""Lambda de ingesta: descarga la TRM completa desde datos.gov.co."""

from urllib.request import urlopen

# Sin $limit, la API devuelve solo 1000 filas y no avisa que faltan datos.
URL_TRM = (
    "https://www.datos.gov.co/resource/32sa-8pi3.csv"
    "?$limit=50000&$order=vigenciadesde"
)
MINIMO_FILAS = 8000


def descargar_trm() -> bytes:
    """Descarga el CSV de la TRM y devuelve su contenido sin modificar."""
    with urlopen(URL_TRM, timeout=20) as respuesta:
        return respuesta.read()


def contar_filas(contenido: bytes) -> int:
    """Cuenta las filas de datos de un CSV, sin incluir el encabezado."""
    lineas = contenido.decode("utf-8").splitlines()
    return len(lineas) - 1  # menos el encabezado


def lambda_handler(event: dict, context: object) -> dict:
    """Punto de entrada: AWS llama a esta función al despertar la Lambda."""
    contenido = descargar_trm()
    filas = contar_filas(contenido)
    print(f"Descargadas {filas} filas ({len(contenido)} bytes)")

    if filas < MINIMO_FILAS:
        raise ValueError(f"Solo llegaron {filas} filas")

    return {"filas": filas, "bytes": len(contenido)}


if __name__ == "__main__":
    # Permite probarla en el PC: python src/ingesta/lambda_function.py
    print(lambda_handler({}, None))
