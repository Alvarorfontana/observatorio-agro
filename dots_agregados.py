"""DOTS Observatorio Agregados.

Funciones numéricas sin dependencia de proveedores: agregación de muestras raster
georreferenciadas en celdas métricas, control de calidad, vigor y análisis temporal.
Las muestras deben proceder de una fuente real; este módulo no genera píxeles sintéticos.
"""
from __future__ import annotations

from collections import defaultdict
from datetime import date
from math import cos, floor, isfinite, radians, sqrt
from statistics import median


SCL_VALID = {4, 5}  # vegetación y suelo desnudo; agua, nubes, sombras y nieve se excluyen.
NDVI_ABSOLUTE_FLOOR = 0.30
NDVI_RELATIVE_FACTOR = 0.65
LOW_CANOPY_MEDIAN = 0.35


def _number(value, name):
    try:
        result = float(value)
    except (TypeError, ValueError):
        raise ValueError(f"{name} debe ser numérico") from None
    if not isfinite(result):
        raise ValueError(f"{name} debe ser finito")
    return result


def validate_polygon(polygon):
    if not isinstance(polygon, list) or len(polygon) < 3 or len(polygon) > 1000:
        raise ValueError("El lote debe contener entre 3 y 1000 vértices [lat, lon]")
    points = []
    for point in polygon:
        if not isinstance(point, (list, tuple)) or len(point) < 2:
            raise ValueError("Cada vértice debe ser [lat, lon]")
        lat, lon = _number(point[0], "latitud"), _number(point[1], "longitud")
        if not -90 <= lat <= 90 or not -180 <= lon <= 180:
            raise ValueError("Coordenadas fuera de rango")
        points.append((lat, lon))
    if points[0] == points[-1]:
        points.pop()
    if len(points) < 3:
        raise ValueError("El polígono necesita tres vértices distintos")
    return points


def _project(points):
    """Proyección equirectangular local en metros, adecuada para lotes compactos."""
    lat0 = radians(sum(p[0] for p in points) / len(points))
    origin_lat = sum(p[0] for p in points) / len(points)
    origin_lon = sum(p[1] for p in points) / len(points)
    return [
        ((lon - origin_lon) * 111320.0 * cos(lat0), (lat - origin_lat) * 110540.0)
        for lat, lon in points
    ], (origin_lat, origin_lon, lat0)


def _inside(x, y, ring):
    inside = False
    j = len(ring) - 1
    for i, (xi, yi) in enumerate(ring):
        xj, yj = ring[j]
        if (yi > y) != (yj > y):
            cross = (xj - xi) * (y - yi) / ((yj - yi) or 1e-15) + xi
            if x < cross:
                inside = not inside
        j = i
    return inside


def _stats(values):
    if not values:
        return None
    ordered = sorted(values)
    avg = sum(ordered) / len(ordered)
    variance = sum((v - avg) ** 2 for v in ordered) / len(ordered)
    return {
        "count": len(ordered),
        "mean": round(avg, 4),
        "median": round(median(ordered), 4),
        "min": round(ordered[0], 4),
        "max": round(ordered[-1], 4),
        "std": round(sqrt(variance), 4),
    }


def classify_vigour(ndvi):
    if ndvi < 0.2:
        return "muy_bajo"
    if ndvi < 0.4:
        return "bajo"
    if ndvi < 0.6:
        return "moderado"
    return "alto"


def aggregate_pixels(polygon, pixels, pixel_size_m=10, grid_size_m=100, source=None, acquired_at=None):
    """Agrupa centros de píxel en una cuadrícula métrica y recorta por el polígono.

    Cada píxel cuenta una sola vez. El área observada se calcula como N*píxel²,
    no como el área completa de las celdas de la cuadrícula, que pueden sobresalir
    del lote. Para una resolución de 10 m, una celda de 100 m reúne como máximo
    10 x 10 píxeles (1 ha), no 10 m².
    """
    points = validate_polygon(polygon)
    pixel_size_m = _number(pixel_size_m, "pixel_size_m")
    grid_size_m = _number(grid_size_m, "grid_size_m")
    ratio = grid_size_m / pixel_size_m if pixel_size_m else 0
    if pixel_size_m <= 0 or grid_size_m < pixel_size_m or grid_size_m > 5000 or abs(ratio - round(ratio)) > 1e-8:
        raise ValueError("Resoluciones inválidas: grid_size_m debe ser múltiplo de pixel_size_m y <= 5000")
    if not isinstance(pixels, list) or not pixels or len(pixels) > 100000:
        raise ValueError("pixels debe contener entre 1 y 100000 muestras")
    ring, origin = _project(points)
    xs, ys = [p[0] for p in ring], [p[1] for p in ring]
    min_x, min_y = min(xs), min(ys)
    cells = defaultdict(list)
    seen = set()
    rejected = defaultdict(int)

    for item in pixels:
        if not isinstance(item, dict):
            rejected["registro_invalido"] += 1
            continue
        try:
            lat = _number(item.get("lat"), "lat")
            lon = _number(item.get("lon"), "lon")
            if not -90 <= lat <= 90 or not -180 <= lon <= 180:
                raise ValueError("coordenadas fuera de rango")
            ndvi = _number(item.get("ndvi"), "ndvi")
            scl = int(item.get("scl"))
        except (ValueError, TypeError):
            rejected["registro_invalido"] += 1
            continue
        if not -1 <= ndvi <= 1:
            rejected["ndvi_fuera_de_rango"] += 1
            continue
        if scl not in SCL_VALID:
            rejected["mascara_scl"] += 1
            continue
        lat0, lon0, lat0_rad = origin
        x = (lon - lon0) * 111320.0 * cos(lat0_rad)
        y = (lat - lat0) * 110540.0
        if not _inside(x, y, ring):
            rejected["fuera_del_lote"] += 1
            continue
        # Deduplicación espacial para no contar dos veces un mismo centro de píxel.
        pixel_key = (round(x / pixel_size_m), round(y / pixel_size_m))
        if pixel_key in seen:
            rejected["pixel_duplicado"] += 1
            continue
        seen.add(pixel_key)
        gx = floor((x - min_x) / grid_size_m)
        gy = floor((y - min_y) / grid_size_m)
        cells[(gx, gy)].append(item | {"_x": x, "_y": y, "_ndvi": ndvi})

    if not seen:
        raise ValueError("No quedaron píxeles válidos dentro del lote después de aplicar SCL y geometría")

    all_ndvi = [p["_ndvi"] for rows in cells.values() for p in rows]
    field_median = median(all_ndvi)
    low_canopy = field_median < LOW_CANOPY_MEDIAN
    failure_threshold = NDVI_ABSOLUTE_FLOOR if low_canopy else max(
        NDVI_ABSOLUTE_FLOOR, NDVI_RELATIVE_FACTOR * field_median
    )
    cell_rows = []
    zone_counts = defaultdict(int)
    weak_pixels = 0
    pixel_area_ha = pixel_size_m * pixel_size_m / 10000.0
    lat0, lon0, lat0_rad = origin

    def local_to_lonlat(x, y):
        return [lon0 + x / (111320.0 * cos(lat0_rad)), lat0 + y / 110540.0]

    for (gx, gy), rows in sorted(cells.items()):
        values = [p["_ndvi"] for p in rows]
        stats = _stats(values)
        zone = classify_vigour(stats["mean"])
        zone_counts[zone] += len(rows)
        weak = sum(v < failure_threshold for v in values)
        weak_pixels += weak
        extra = {}
        for key in ("ndre", "evi", "savi", "ndmi", "ndwi", "lswi"):
            vals = []
            for p in rows:
                try:
                    v = _number(p.get(key), key)
                    if -2 <= v <= 2:
                        vals.append(v)
                except ValueError:
                    continue
            if vals:
                extra[key] = _stats(vals)
        x0, y0 = min_x + gx * grid_size_m, min_y + gy * grid_size_m
        x1, y1 = x0 + grid_size_m, y0 + grid_size_m
        ring_geo = [local_to_lonlat(x, y) for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0))]
        cell_rows.append({
            "grid": [gx, gy],
            "geometry": {"type": "Polygon", "coordinates": [ring_geo]},
            "bounds_local_m": [
                round(min_x + gx * grid_size_m, 2), round(min_y + gy * grid_size_m, 2),
                round(min_x + (gx + 1) * grid_size_m, 2), round(min_y + (gy + 1) * grid_size_m, 2)
            ],
            "pixels": stats["count"],
            "observed_area_ha": round(stats["count"] * pixel_area_ha, 4),
            "ndvi": stats,
            "vigour_class": zone,
            "potential_underperformance_pixels": weak,
            "potential_underperformance_ha": round(weak * pixel_area_ha, 4),
            "indices": extra,
        })

    total = len(all_ndvi)
    return {
        "status": "recibido",
        "source": source or "no_especificada",
        "acquired_at": acquired_at,
        "sensor_resolution_m": pixel_size_m,
        "grid_size_m": grid_size_m,
        "grid_origin": {"lat": round(origin[0], 7), "lon": round(origin[1], 7),
                        "coordinate_model": "equirectangular local; suitable only for compact lots"},
        "pixels_per_full_cell_max": int(round((grid_size_m / pixel_size_m) ** 2)),
        "valid_pixels": total,
        "observed_area_ha": round(total * pixel_area_ha, 4),
        "field_ndvi": _stats(all_ndvi),
        "failure_detection": {
            "threshold": round(failure_threshold, 4),
            "basis": "absolute_only_low_canopy" if low_canopy else "absolute_and_relative_to_field_median",
            "field_median": round(field_median, 4),
            "potential_underperformance_pixels": weak_pixels,
            "potential_underperformance_ha": round(weak_pixels * pixel_area_ha, 4),
            "potential_underperformance_share": round(weak_pixels / total, 4),
            "interpretation": "Señal de vigor bajo para verificación en terreno; no diagnostica la causa."
        },
        "vigour_area": {
            key: {"pixels": zone_counts.get(key, 0),
                  "area_ha": round(zone_counts.get(key, 0) * pixel_area_ha, 4),
                  "share": round(zone_counts.get(key, 0) / total, 4)}
            for key in ("muy_bajo", "bajo", "moderado", "alto")
        },
        "cells": cell_rows,
        "quality": {
            "rejected": dict(rejected),
            "scl_kept": sorted(SCL_VALID),
            "cloud_shadow_cirrus_snow_water_excluded": True,
            "pixel_centres_outside_polygon_excluded": True,
            "duplicate_pixel_centres_excluded": True
        },
        "limitations": [
            "Las hectáreas observadas son píxeles válidos por superficie nominal de píxel; no equivalen a un relevamiento parcelario.",
            "Las clases NDVI son orientativas y deben calibrarse por cultivo, región y etapa fenológica.",
            "Vigor bajo es una alerta de inspección, no un diagnóstico de enfermedad, plaga, sequía ni deficiencia nutricional.",
            "La proyección local equirectangular es apropiada para lotes compactos; no para regiones extensas."
        ]
    }


def _parse_date(value):
    try:
        return date.fromisoformat(str(value)[:10])
    except (TypeError, ValueError):
        raise ValueError("Cada observación necesita fecha ISO YYYY-MM-DD") from None


def _slope_per_day(rows):
    if len(rows) < 2:
        return None
    parsed = [date.fromisoformat(r["date"]) for r in rows]
    x = [(d - parsed[0]).days for d in parsed]
    y = [r["ndvi"] for r in rows]
    xm, ym = sum(x) / len(x), sum(y) / len(y)
    den = sum((v - xm) ** 2 for v in x)
    return None if den == 0 else round(sum((a - xm) * (b - ym) for a, b in zip(x, y)) / den, 6)


def analyze_timeseries(observations, wet_months=(11, 12, 1, 2, 3), dry_months=(6, 7, 8, 9)):
    """Resume NDVI temporal, marca valores atípicos robustos y estima velocidad."""
    if not isinstance(observations, list) or not 2 <= len(observations) <= 1000:
        raise ValueError("Se requieren entre 2 y 1000 observaciones")
    rows = []
    for item in observations:
        if not isinstance(item, dict):
            continue
        d = _parse_date(item.get("date") or item.get("datetime"))
        v = _number(item.get("ndvi_mean", item.get("ndvi")), "ndvi")
        if not -1 <= v <= 1:
            raise ValueError("NDVI fuera del rango [-1, 1]")
        rows.append({"date": d.isoformat(), "date_obj": d, "ndvi": v})
    rows.sort(key=lambda r: r["date_obj"])
    if len(rows) < 2:
        raise ValueError("No hay suficientes observaciones válidas")
    values = [r["ndvi"] for r in rows]
    baseline = median(values)
    mad = median([abs(v - baseline) for v in values])
    robust_scale = max(1.4826 * mad, 0.02)
    for i, row in enumerate(rows):
        window = values[max(0, i - 3):min(len(values), i + 4)]
        local_median = median(window)
        local_mad = median([abs(v - local_median) for v in window])
        threshold = max(3.0 * 1.4826 * local_mad, 0.02)
        row["outlier"] = abs(row["ndvi"] - local_median) > threshold and len(window) >= 5
        row["robust_anomaly_score"] = round((row["ndvi"] - baseline) / robust_scale, 2)
        row["velocity_ndvi_per_day"] = None if i == 0 else round(
            (row["ndvi"] - rows[i - 1]["ndvi"]) /
            max(1, (row["date_obj"] - rows[i - 1]["date_obj"]).days), 6
        )
    for row in rows:
        row.pop("date_obj")

    clean = [r for r in rows if not r["outlier"]]
    if not clean:
        clean = rows
    month_values = defaultdict(list)
    for row in clean:
        month_values[int(row["date"][5:7])].append(row["ndvi"])
    wet = [v for m in wet_months for v in month_values.get(int(m), [])]
    dry = [v for m in dry_months for v in month_values.get(int(m), [])]
    current = rows[-1]
    enough_history = len(rows) >= 6
    return {
        "status": "recibido",
        "observations": rows,
        "summary": {
            "n": len(rows),
            "valid_after_outlier_screen": len(clean),
            "first_date": rows[0]["date"],
            "last_date": rows[-1]["date"],
            "ndvi_mean": round(sum(r["ndvi"] for r in clean) / len(clean), 4),
            "ndvi_median": round(median([r["ndvi"] for r in clean]), 4),
            "ndvi_min": round(min(r["ndvi"] for r in clean), 4),
            "ndvi_max": round(max(r["ndvi"] for r in clean), 4),
            "trend_ndvi_per_day": _slope_per_day(clean),
            "latest_ndvi": round(current["ndvi"], 4),
            "latest_velocity_ndvi_per_day": current["velocity_ndvi_per_day"],
            "latest_robust_anomaly_score": current["robust_anomaly_score"] if enough_history else None,
            "historical_baseline_available": enough_history,
            "wet_month_median": round(median(wet), 4) if wet else None,
            "dry_month_median": round(median(dry), 4) if dry else None,
            "dry_minus_wet": round(median(dry) - median(wet), 4) if wet and dry else None,
            "variation_label": (
                "aumento" if current["velocity_ndvi_per_day"] is not None and current["velocity_ndvi_per_day"] > 0.001
                else "descenso" if current["velocity_ndvi_per_day"] is not None and current["velocity_ndvi_per_day"] < -0.001
                else "estable_o_indeterminado"
            )
        },
        "method": {
            "outlier_screen": "Hampel local con mediana y MAD; no elimina ni oculta la observación original",
            "anomaly_score": "desvío robusto respecto de la mediana de la serie completa",
            "minimum_observations_for_baseline": 6,
            "seasonal_months_are_configurable": True,
            "phenology": "No se asignan etapas de cultivo sin especie, fecha de siembra y calibración local."
        }
    }


def spearman_lag_correlations(ndvi_monthly, rainfall_monthly, lags=(0, 1, 2, 3)):
    """Correlación de Spearman entre NDVI mensual y lluvia acumulada de ventanas previas."""
    def rank(values):
        ordered = sorted((v, i) for i, v in enumerate(values))
        ranks = [0.0] * len(values)
        i = 0
        while i < len(ordered):
            j = i + 1
            while j < len(ordered) and ordered[j][0] == ordered[i][0]:
                j += 1
            avg = (i + 1 + j) / 2
            for _, idx in ordered[i:j]:
                ranks[idx] = avg
            i = j
        return ranks

    keys = sorted(set(ndvi_monthly) & set(rainfall_monthly))
    results = {}
    for lag in lags:
        pairs = []
        for key in keys:
            year, month = map(int, key.split("-"))
            prior = []
            y, m = year, month
            for _ in range(int(lag) + 1):
                prior.append(f"{y:04d}-{m:02d}")
                m -= 1
                if m == 0:
                    y, m = y - 1, 12
            if all(k in rainfall_monthly for k in prior):
                pairs.append((float(ndvi_monthly[key]), sum(float(rainfall_monthly[k]) for k in prior)))
        if len(pairs) < 4:
            results[str(lag)] = {"n": len(pairs), "spearman_r": None}
            continue
        rx, ry = rank([p[0] for p in pairs]), rank([p[1] for p in pairs])
        mx, my = sum(rx) / len(rx), sum(ry) / len(ry)
        denx = sum((v - mx) ** 2 for v in rx)
        deny = sum((v - my) ** 2 for v in ry)
        corr = None if not denx or not deny else sum((x - mx) * (y - my) for x, y in zip(rx, ry)) / sqrt(denx * deny)
        results[str(lag)] = {"n": len(pairs), "spearman_r": None if corr is None else round(corr, 4)}
    return results
