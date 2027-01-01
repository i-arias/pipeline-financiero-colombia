# Pipeline de indicadores financieros de Colombia en AWS

Pipeline de datos sin servidores que recoge cada día indicadores financieros de Colombia y
los prepara para responder preguntas de negocio. Hoy descarga la TRM (tasa de cambio oficial
del dólar) de forma automática; las demás fuentes y el dashboard están en construcción.

## Estado del proyecto

| Componente | Estado |
|---|---|
| Ingesta diaria de la TRM en S3 | ✅ En funcionamiento |
| Alertas por correo si la ingesta falla o no se ejecuta | ✅ En funcionamiento |
| Transformación a Parquet y calidad de datos | 🔜 Siguiente |
| Inflación, tasa de política monetaria y tasas por entidad | Pendiente |
| Modelo estrella y consultas en Athena | Pendiente |
| Infraestructura en Terraform, pruebas con pytest y CI | Pendiente |
| Dashboard en Power BI | Pendiente |

## Qué funciona hoy

```
EventBridge Scheduler ──→ Lambda (Python 3.12) ──→ S3  raw/trm/fecha_ingesta=AAAA-MM-DD/
  7:00 a. m. Colombia          │
                               └──→ CloudWatch Alarms ──→ SNS ──→ correo
```

Cada mañana la Lambda descarga la serie completa de la TRM desde
[datos.gov.co](https://www.datos.gov.co/resource/32sa-8pi3.csv) (más de 8.400 registros, desde
1991), revisa que haya llegado completa y guarda una copia sin modificar en S3.

## Decisiones de diseño

- **Los datos crudos no se modifican.** Cada día tiene su carpeta y el bucket guarda
  versiones, así que cualquier resultado se puede reconstruir desde el origen.
- **Repetir la ingesta no duplica datos.** La clave depende solo de la fecha: un reintento
  del mismo día reemplaza el archivo.
- **Fallar antes que guardar datos incompletos.** La API entrega solo 1.000 filas si no se
  pide un límite mayor, y no avisa. La Lambda se detiene si recibe menos de 8.000.
- **Dos alarmas para dos fallas distintas.** Una avisa si la Lambda termina con error; la
  otra, si pasa un día sin ejecuciones, algo que la primera no puede ver. Ambas se probaron
  provocando la alerta.
- **Mínimo privilegio.** El rol de la Lambda solo puede escribir en `raw/trm/` y en sus
  registros: no puede leer, listar ni borrar datos.
- **Memoria elegida con mediciones.** Pasar de 128 a 256 MB redujo la ejecución de 4,1 a
  2,0 segundos, con un consumo facturado 8 % mayor.

## Arquitectura objetivo

```
EventBridge Scheduler → Lambda (ingesta) → S3 raw/ → Lambda (transformación)
→ S3 processed/ (Parquet particionado por fecha) → Athena (modelo estrella) → Power BI
```

La infraestructura actual se creó desde la consola de AWS y se pasará a Terraform.

## Preguntas de negocio

1. ¿Qué entidades tienen el crédito de consumo más caro y cómo evoluciona su diferencia
   frente al promedio del mercado?
2. ¿Cuál es el margen entre tasas de captación y de colocación por entidad?
3. ¿Con cuánto rezago reaccionan las tasas de los bancos cuando el Banco de la República
   cambia su tasa?
4. ¿Cómo se relacionan la TRM y la inflación?

## Cómo ejecutarlo

Requiere Python 3.12, un bucket de S3 y una sesión de AWS activa con permiso para escribir
en él.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

$env:BUCKET_DATOS = "nombre-de-tu-bucket"
python src/ingesta/lambda_function.py
```

El último comando descarga la TRM y la guarda en el bucket, igual que la Lambda.

## Estructura

```
src/ingesta/          descarga de datos de las fuentes
src/transformacion/   limpieza, calidad de datos y conversión a Parquet (pendiente)
tests/                pruebas con pytest (pendiente)
```
