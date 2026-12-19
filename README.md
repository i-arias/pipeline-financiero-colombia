# Pipeline de indicadores financieros de Colombia en AWS

Pipeline automático diario que recoge indicadores financieros de Colombia (TRM, inflación,
tasa de política monetaria y tasas de interés por entidad), los transforma y los publica
en un dashboard que responde preguntas de negocio.

> Proyecto en construcción.

## Arquitectura objetivo

```
EventBridge Scheduler → Lambda (ingesta) → S3 raw/ → Lambda (transformación)
→ S3 processed/ (Parquet particionado por fecha) → Athena (modelo estrella) → Power BI
```

Infraestructura en Terraform, pruebas con pytest y LocalStack, CI con GitHub Actions.

## Preguntas de negocio

1. ¿Qué entidades tienen el crédito de consumo más caro y cómo evoluciona su diferencia
   frente al promedio del mercado?
2. ¿Cuál es el margen entre tasas de captación y de colocación por entidad?
3. ¿Con cuánto rezago reaccionan las tasas de los bancos cuando el Banco de la República
   cambia su tasa?
4. ¿Cómo se relacionan la TRM y la inflación?

## Cómo correrlo localmente

Requiere Python 3.12.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## Estructura

```
src/ingesta/          descarga de datos de las fuentes
src/transformacion/   limpieza, calidad de datos y conversión a Parquet
sql/                  consultas de negocio en SQL
tests/                pruebas con pytest
```
