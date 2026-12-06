"""radiacion_goes — radiación solar medida por satélite en un punto (GOES-19 y respaldo MSG/SARAH3), vía Open-Meteo.

Fuente: Open-Meteo Satellite Radiation API, modelo «satellite_radiation_seamless» (elige el mejor satélite para el
punto: en Sudamérica, GOES-19 de NOAA cada 10 min con ~20 min de demora, archivo desde el 7-abr-2025). Es una
estimación a partir de las nubes vistas por el satélite, no una medición en el suelo: es orientativa.
Lectura: radiación global diaria en MJ/m². En la llanura pampeana y el NEA, un día de verano despejado ronda 25-30
MJ/m²; un día nublado, menos de 10. Las horas de sol se cuentan cuando la radiación directa supera 120 W/m² (OMM).
Límites: resolución ~2-5 km (no distingue lotes vecinos); con nubes finas o humo puede sobrestimar.
Licencia: uso no comercial gratuito (open-meteo.com/en/terms), atribución «Open-Meteo».
"""
import requests

URL = 'https://satellite-api.open-meteo.com/v1/archive'
FUENTE = 'Open-Meteo Satellite Radiation API (NOAA GOES-19 / EUMETSAT)'


def diarios(d):
    """Horas (W/m² medio de cada hora) → por día: MJ/m² y horas de sol. Un día cuenta si tiene al menos 20 horas."""
    h = d.get('hourly') or {}
    por = {}
    for t, g, dr in zip(h.get('time') or [], h.get('shortwave_radiation') or [], h.get('direct_radiation') or [None] * 10**6):
        dia = t[:10]
        x = por.setdefault(dia, [0.0, 0, 0])
        if g is not None:
            x[0] += g * 3600 / 1e6; x[1] += 1
        if dr is not None and dr > 120:
            x[2] += 1
    return {'daily': {'time': [k for k, v in sorted(por.items()) if v[1] >= 20],
                      'shortwave_radiation_sum': [v[0] for k, v in sorted(por.items()) if v[1] >= 20],
                      'sunshine_duration': [v[2] * 3600 for k, v in sorted(por.items()) if v[1] >= 20]}}


def resumir(d):
    """Respuesta de Open-Meteo → días con radiación (MJ/m²) y horas de sol, más una lectura."""
    dd = d.get('daily') or {}
    dias = []
    for i, t in enumerate(dd.get('time') or []):
        rad = (dd.get('shortwave_radiation_sum') or [None] * (i + 1))[i]
        sol = (dd.get('sunshine_duration') or [None] * (i + 1))[i]
        if rad is None:
            continue
        dias.append({'fecha': t, 'radiacion_mj_m2': round(rad, 1), 'horas_sol': round(sol / 3600, 1) if sol is not None else None})
    if not dias:
        raise ValueError('El satélite no devolvió radiación para este punto')
    prom = sum(x['radiacion_mj_m2'] for x in dias) / len(dias)
    nublados = sum(1 for x in dias if x['radiacion_mj_m2'] < 10)
    return {'dias': dias, 'periodo': f"{dias[0]['fecha']} a {dias[-1]['fecha']}",
            'promedio_mj_m2': round(prom, 1), 'dias_nublados': nublados,
            'rangos': {'despejado_verano': '25-30 MJ/m²', 'nublado': 'menos de 10 MJ/m²'},
            'lectura': (f"Entre {dias[0]['fecha']} y {dias[-1]['fecha']} el satélite estimó en promedio {prom:.1f} MJ/m² por día; "
                        f"{nublados} de {len(dias)} días fueron muy nublados (menos de 10 MJ/m²). Estimación satelital, orientativa."),
            'metodo': __doc__.split('\n\n', 1)[1].strip()}


def consultar(lat, lon, dias=7):
    if not (-60 <= lat <= 15 and -95 <= lon <= -30):
        raise ValueError('Fuera de Sudamérica')
    r = requests.get(URL, params={'latitude': lat, 'longitude': lon, 'models': 'satellite_radiation_seamless',
                                  'hourly': 'shortwave_radiation,direct_radiation', 'past_days': dias,
                                  'forecast_days': 1, 'timezone': 'America/Argentina/Buenos_Aires'}, timeout=20)
    r.raise_for_status()
    out = resumir(diarios(r.json()))
    out.update(fuente=FUENTE, tipo='estimacion_satelital', lat=lat, lon=lon)
    return out
