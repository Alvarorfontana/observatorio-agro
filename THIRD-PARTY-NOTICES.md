# Avisos de terceros · DOTS / Campo

DOTS usa software libre y datos públicos. La lista completa, con licencias y forma de cita, está en la web: `/licencias`.
Este archivo conserva los avisos que algunas licencias piden mantener junto al código.

## Código adaptado

### TailAdmin · free-react-tailwind-admin-dashboard
https://github.com/TailAdmin/free-react-tailwind-admin-dashboard

MIT License · Copyright (c) 2023 TailAdmin

Permission is hereby granted, free of charge, to any person obtaining a copy of this software and associated
documentation files (the "Software"), to deal in the Software without restriction, including without limitation the
rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit
persons to whom the Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all copies or substantial portions of the
Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE
WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR
COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR
OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

### Otros proyectos de referencia
- Carbon Design System (IBM) · Apache-2.0 · reglas visuales del tema oscuro, sin copiar componentes.
- xyzservices (GeoPandas) · BSD-3-Clause · catálogo base de capas del mapa.
- xclim (Ouranos) · Apache-2.0 · definiciones de índices agroclimáticos; cálculo propio.
- RF-DETR (Roboflow) · Apache-2.0 · modelo de detección del conteo de ganado (tamaño Nano, pesos COCO).
- supervision (Roboflow) · MIT · recorte en mosaico (SAHI) y marcado de fotos.
- trackers (Roboflow) · Apache-2.0 · seguimiento ByteTrack en videos.
- EarthAlign / MeteoLIP (MBZUAI · ADIA Lab · UC San Diego) - sin licencia declarada en su repositorio; el dataset mezcla fuentes (EM-DAT CC-BY-NC-ND, NOAA dominio público, ERA5 CC-BY). DOTS sólo guarda descripciones y metadatos del dataset liberado y cita la fuente. Ver DOTS-v2.7-EARTHALIGN.md.
- chirps (rOpenSci) · forma de consultar la API pública ClimateSERV; código propio.
- Argos Translate (Argos Open Tech) · MIT · traducción en→es offline de las descripciones de EarthAlign; los modelos (OPUS) se usan sin versionar.

## Librerías
Se instalan desde npm y PyPI con sus propias licencias (React y React DOM MIT, Leaflet BSD-2-Clause, ECharts Apache-2.0,
Lucide ISC, geotiff.js MIT, PMTiles, pbf y @mapbox/vector-tile BSD-3-Clause, polygon-clipping MIT, Flask BSD-3-Clause,
Requests Apache-2.0, Typst Apache-2.0, ReportLab BSD, Pillow MIT-CMU).

## Tipografía
IBM Plex · SIL Open Font License 1.1 (ver `report/fonts/OFL.txt`).

## Datos
Copernicus: «Contiene datos modificados de Copernicus Sentinel y del Servicio de Gestión de Emergencias de Copernicus».
Open-Meteo: datos CC-BY 4.0; la API gratuita es sólo para uso no comercial. ONS Brasil: CC-BY 4.0.
NOAA y USGS: dominio público. NASA: uso libre con cita. INA: datos públicos del Estado argentino.
AlphaEarth Foundations Satellite Embedding (colección GOOGLE/SATELLITE_EMBEDDING/V1/ANNUAL): CC-BY 4.0. «The AlphaEarth Foundations Satellite Embedding dataset is produced by Google and Google DeepMind.» Se usa como segunda opinión en Desmontes.
Sentinel-1 GRD (colección COPERNICUS/S1_GRD de Earth Engine): banda VH, 10 m, modo IW, una pasada cada pocos días; datos Copernicus de libre uso con la cita de arriba. Se usa en barrios populares por radar y como confirmación por radar en Desmontes.

Sentinel-1 RTC (colección `sentinel-1-rtc` de Microsoft Planetary Computer, catálogo STAC público y gratuito, sin clave): banda VV con corrección radiométrica de terreno, 10 m remuestreado a 20 m, una pasada cada 6 a 12 días por órbita. Datos Copernicus de libre uso con la cita de arriba; procesamiento RTC de Microsoft con licencia CC BY 4.0. Se usa en Anegamientos (`scripts/anegamientos.py`).
EarthAlign (MBZUAI · ADIA Lab · UC San Diego): descripciones y metadatos del dataset liberado; ERA5 de Copernicus (CC-BY). Revisar las licencias por fuente antes de un uso comercial.

## Radiación solar satelital (GOES-19 vía Open-Meteo)
- Fuente: Open-Meteo Satellite Radiation API, modelo `satellite_radiation_seamless` (NOAA GOES-19 en Sudamérica; respaldo EUMETSAT MSG/SARAH3).
- Resolución: ~2-5 km; cada 10 min (GOES-19), ~20 min de demora; archivo GOES-19 desde el 7-abr-2025.
- Licencia: uso no comercial gratuito, atribución «Open-Meteo» (open-meteo.com/en/terms). Estimación satelital, orientativa.
