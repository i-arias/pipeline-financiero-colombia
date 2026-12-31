"""Lambda de ingesta: descarga la TRM de datos.gov.co y la guarda en S3 (capa raw)."""

import os
from datetime import date, datetime, timedelta, timezone
from urllib.request import urlopen

import boto3

# Sin $limit, la API devuelve solo 1000 filas y no avisa que faltan datos.
URL_TRM = (
    "https://www.datos.gov.co/resource/32sa-8pi3.csv"
    "?$limit=50000&$order=vigenciadesde"
)
MINIMO_FILAS = 8000

# AWS trabaja en UTC; Colombia está siempre 5 horas atrás.
HORA_COLOMBIA = timezone(timedelta(hours=-5))


def descargar_trm() -> bytes:
    """Descarga el CSV de la TRM y devuelve su contenido sin modificar."""
    with urlopen(URL_TRM, timeout=20) as respuesta:
        return respuesta.read()


def contar_filas(contenido: bytes) -> int:
    """Cuenta las filas de datos de un CSV, sin incluir el encabezado."""
    lineas = contenido.decode("utf-8").splitlines()
    return len(lineas) - 1  # menos el encabezado


def construir_clave(conjunto: str, fecha: date, nombre_archivo: str) -> str:
    """Arma la clave de S3 donde se guarda un archivo en la capa raw."""
    return f"raw/{conjunto}/fecha_ingesta={fecha}/{nombre_archivo}"


def guardar_en_s3(contenido: bytes, bucket: str, clave: str) -> None:
    """Guarda el contenido en el bucket con la clave indicada."""
    s3 = boto3.client("s3")
    s3.put_object(Bucket=bucket, Key=clave, Body=contenido)


def lambda_handler(event: dict, context: object) -> dict:
    """Punto de entrada: AWS llama a esta función al despertar la Lambda."""
    bucket = os.environ["BUCKET_DATOS"]

    contenido = descargar_trm()
    filas = contar_filas(contenido)
    print(f"Descargadas {filas} filas ({len(contenido)} bytes)")

    if filas < MINIMO_FILAS:
        raise ValueError(f"Solo llegaron {filas} filas")

    hoy = datetime.now(HORA_COLOMBIA).date()
    clave = construir_clave("trm", hoy, "trm.csv")
    guardar_en_s3(contenido, bucket, clave)
    print(f"Guardado en {clave}")

    return {"filas": filas, "bytes": len(contenido), "clave": clave}


if __name__ == "__main__":
    # Permite probarla en el PC: python src/ingesta/lambda_function.py
    print(lambda_handler({}, None))
