# DOTS Observatorio Agregados

## Propósito

Ampliación del Observatorio Agro/DOTS para agregar muestras raster por celdas métricas y sumar controles temporales de vigor. No reemplaza los conectores Sentinel-2, los índices espectrales ni la zonificación que ya existen.

## Arquitectura incorporada

- `dots_agregados.py`: núcleo numérico puro, sin credenciales ni llamadas de red. Valida geometría, convierte coordenadas a un plano local métrico para lotes compactos, filtra por SCL, evita duplicados, agrupa centros de píxel, calcula estadísticas y hectáreas observadas, identifica vigor bajo relativo al lote y analiza series temporales con mediana/MAD, velocidad NDVI, estacionalidad configurable y correlación de Spearman con lluvia.
- `dots_agregados_api.py`: Blueprint Flask `/api/dots`; expone agregación de muestras, análisis de series y una ruta que reutiliza el proveedor Sentinel-2 existente.
- `api/index.py`: registra el Blueprint en la misma aplicación Flask; no introduce otro servidor ni otro frontend.
- `tests/test_dots_agregados.py`: pruebas offline para máscara, geometría, superficie, duplicados, anomalías y lluvia.
- `/api/dots/serie-sentinel`: consulta escenas reales mediante `vegetation.ndvi_open`; no crea datos de reemplazo.
- `/api/dots/agregados`: recibe muestras por píxel de un proveedor raster. Es una interfaz de agregación, no un descargador de escenas: la ruta existente de Planetary Computer entrega estadísticas zonales e imágenes PNG, no la matriz georreferenciada de valores por píxel necesaria para construir la cuadrícula.

## Capacidades

| Capacidad | Incorporación |
| --- | --- |
| Cuadrícula métrica 10/20/50/100 m | Núcleo de agregación parametrizable |
| Máscara SCL | Conserva clases 4 y 5; excluye nubes, cirros, sombras, nieve y agua |
| Duplicados y recorte parcelario | Rechaza centros repetidos y centros fuera del polígono |
| Hectáreas observadas | Cuenta píxeles válidos × resolución²; no confunde el tamaño de celda con el tamaño del píxel |
| Vigor por zonas | Cuatro clases descriptivas; umbrales orientativos |
| Áreas potencialmente débiles | Umbral absoluto y relativo a la mediana del propio lote |
| Historia NDVI | Serie real Sentinel-2 existente y análisis robusto temporal |
| Anomalías | Mediana/MAD; la observación original se conserva y se marca |
| Velocidad NDVI | Diferencia diaria entre observaciones |
| Estacionalidad | Meses húmedos/secos configurables, no impuestos como universales |
| Lluvia y vegetación | Correlación de Spearman con acumulados de lluvia de 1 a N meses |
| Diagnóstico agronómico | No se diagnostica enfermedad, plaga, sequía ni causa de estrés |

## API

### `GET /api/dots/health`

Informa capacidades y que el módulo necesita muestras raster reales para la cuadrícula.

### `POST /api/dots/agregados`

Ejemplo de cuerpo:

```json
{
  "polygon": [[-28.51, -59.05], [-28.51, -59.03], [-28.49, -59.03], [-28.49, -59.05]],
  "pixel_size_m": 10,
  "grid_size_m": 100,
  "source": "Sentinel-2 L2A",
  "acquired_at": "2026-11-20",
  "pixels": [
    {"lat": -28.50, "lon": -59.04, "ndvi": 0.62, "scl": 4, "ndmi": 0.14}
  ]
}
```

El ejemplo es ilustrativo del contrato, no un conjunto de datos observado. En operación, `pixels` debe provenir del raster real y contener los centros geográficos de los píxeles y su clase SCL. Se limita la solicitud a 100.000 muestras.

### `POST /api/dots/serie`

Recibe observaciones reales con `date` y `ndvi_mean`. Permite indicar `wet_months` y `dry_months` según región y cultivo. Opcionalmente recibe `rainfall_monthly` como objeto `YYYY-MM: milímetros`; la serie NDVI se agrega por mes y se calcula Spearman para los retardos solicitados en `rainfall_lags`. La lluvia debe provenir de una fuente meteorológica real; no se rellena ningún mes ausente.

### `POST /api/dots/serie-sentinel`

Recibe `polygon`, `days` (30–730) y `scenes` (2–10). Consulta el conector Sentinel-2 existente, conserva sólo escenas válidas y devuelve tendencia, velocidad y anomalías.

## Corrección del prototipo de agregación inicial

1. **Nube no es NDVI negativo.** No se debe sumar/restar un valor artificial como -0,5 para representar nubes. La calidad se resuelve antes del cálculo mediante SCL y los píxeles inválidos se excluyen de todas las estadísticas.
2. **El polígono debe aplicarse.** No alcanza con declararlo: cada centro de píxel debe comprobarse contra el polígono del lote. Los puntos externos no entran en la media ni en la cuadrícula.
3. **10 m y 100 m no son lo mismo.** Un píxel Sentinel-2 de 10 × 10 m ocupa 100 m² = 0,01 ha. Agrupar 10 píxeles por lado produce una celda de 100 × 100 m = 1 ha. Una matriz de 100 × 100 píxeles de 10 m cubre 1 km² = 100 ha.
4. **EPSG:4326 expresa grados.** No se asigna ese CRS a índices de matriz o coordenadas locales. Los centros de píxel deben conservar georreferenciación real; la cuadrícula se calcula en metros en una proyección local apropiada para el tamaño del lote.
5. **No se inventa superficie.** La superficie observada se informa como cantidad de píxeles válidos por superficie nominal del píxel. No se asigna a toda la celda de cuadrícula cuando ésta sobresale del límite del lote.
6. **El umbral relativo depende del lote.** Se compara con la mediana del propio lote, y se suspende la comparación relativa cuando la mediana indica que el dosel todavía es escaso. Una alerta exige verificación en campo.
7. **La estacionalidad no es universal.** Los meses húmedos/secos son parámetros, no una regla fija para todo el país ni para todos los cultivos.

## Referencias técnicas y atribución

Esta implementación utiliza patrones metodológicos generales de cuatro proyectos públicos, sin importar sus aplicaciones completas ni sus dependencias:

- CropWatch: umbral absoluto + relativo al lote, áreas en hectáreas, control de límites parcelarios y advertencia sobre resolución espacial. No se copió código; no se encontró una licencia de reutilización en la raíz consultada.
- SAF Monitor (MIT): control robusto de valores atípicos mediante mediana/MAD, métricas estacionales y correlaciones retardadas con lluvia. No se incorporó su detector DeepForest porque requiere imágenes de dron y validación específica.
- CropSense (MIT): separación entre rutas, orquestación, pasarela de datos y métricas numéricas puras; advertencias de calidad y prohibición de convertir un cambio de NDVI en diagnóstico causal.
- QuantAgri: el repositorio incluye una licencia propietaria que prohíbe copiar, modificar, adaptar algoritmos o crear obras derivadas sin permiso escrito. Por eso no se utilizó como fuente de código, algoritmos ni modelos y no se incorporó ninguna parte de su implementación. Sólo se lo evaluó como referencia descriptiva de una arquitectura de pipelines históricos/diarios; las funciones temporales de este módulo son implementaciones independientes y generales.

## Límites y trabajo pendiente

- La cuadrícula requiere un adaptador raster que entregue valores por píxel con geotransformación, resolución y máscara. El conector actual entrega estadística zonal y PNG; no se debe reconstruir NDVI numérico desde colores de un PNG.
- La proyección local equirectangular se limita a lotes compactos. Para superficies grandes o límites complejos se deberá usar una proyección adecuada o cálculo geodésico.
- Los umbrales NDVI de ejemplo no son calibración agronómica. La calibración requiere cultivo, fechas de siembra, etapa fenológica y observaciones independientes de campo.
- No se añadió un entrenamiento ML ni una predicción de rendimiento: no hay en este repositorio una base de rendimiento de campo validada para entrenar y medir esos modelos.
- Esta rama no activa despliegues, tareas programadas ni credenciales nuevas.
