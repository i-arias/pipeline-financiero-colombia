"""Sube la copia local de la TRM a la capa raw del bucket de datos."""

import os
import sys
from datetime import date
from pathlib import Path

import boto3

ARCHIVO_TRM = Path("data/trm.csv")


def construir_clave(conjunto: str, fecha: date, nombre_archivo: str) -> str:
    """Arma la clave de S3 donde se guarda un archivo en la capa raw.

    Ejemplo: construir_clave("trm", date(2026, 12, 31), "trm.csv")
    devuelve "raw/trm/fecha_ingesta=2026-12-31/trm.csv".
    """
    return f"raw/{conjunto}/fecha_ingesta={fecha}/{nombre_archivo}"


def subir_archivo(ruta: Path, bucket: str, clave: str) -> None:
    """Sube un archivo local al bucket con la clave indicada."""
    s3 = boto3.client("s3")
    s3.upload_file(str(ruta), bucket, clave)


def main() -> None:
    """Lee la configuración, arma la clave y sube el archivo."""
    bucket = os.environ.get("BUCKET_DATOS")
    if not bucket:
        sys.exit("Falta la variable de entorno BUCKET_DATOS.")

    clave = construir_clave("trm", date.today(), ARCHIVO_TRM.name)
    print(f"Clave: {clave}")

    subir_archivo(ARCHIVO_TRM, bucket, clave)
    print("Archivo subido.")


if __name__ == "__main__":
    main()
