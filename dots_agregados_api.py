"""API para DOTS Observatorio Agregados. No descarga ni inventa muestras raster."""
from collections import defaultdict
from statistics import median

from flask import Blueprint, jsonify, request

import dots_agregados as da

dots_agregados_api = Blueprint("dots_agregados_api", __name__, url_prefix="/api/dots")


def _polygon(data):
    polygon = data.get("polygon")
    return da.validate_polygon(polygon)


@dots_agregados_api.get("/health")
def health():
    return jsonify({
        "status": "ok",
        "module": "DOTS Observatorio Agregados",
        "capabilities": ["grid_aggregation", "quality_mask", "vigour_zones",
                         "relative_underperformance", "temporal_anomalies",
                         "ndvi_velocity", "seasonal_summary", "rainfall_lag_correlation"],
        "pixel_source_required": True
    })


@dots_agregados_api.post("/agregados")
def aggregate():
    data = request.get_json(silent=True) or {}
    try:
        polygon = _polygon(data)
        result = da.aggregate_pixels(
            polygon=polygon,
            pixels=data.get("pixels"),
            pixel_size_m=data.get("pixel_size_m", 10),
            grid_size_m=data.get("grid_size_m", 100),
            source=str(data.get("source") or "no_especificada")[:120],
            acquired_at=str(data.get("acquired_at") or "")[:40] or None
        )
        result["module"] = "DOTS Observatorio Agregados"
        return jsonify(result)
    except ValueError as exc:
        return jsonify({"status": "sin_dato", "error": str(exc)}), 400


@dots_agregados_api.post("/serie")
def series():
    data = request.get_json(silent=True) or {}
    try:
        observations = data.get("observations")
        result = da.analyze_timeseries(
            observations,
            wet_months=data.get("wet_months", (11, 12, 1, 2, 3)),
            dry_months=data.get("dry_months", (6, 7, 8, 9))
        )
        rainfall = data.get("rainfall_monthly")
        if rainfall is not None:
            if not isinstance(rainfall, dict):
                raise ValueError("rainfall_monthly debe ser un objeto YYYY-MM: mm")
            grouped = defaultdict(list)
            for row in observations:
                if not isinstance(row, dict):
                    continue
                key = str(row.get("date") or row.get("datetime") or "")[:7]
                if len(key) == 7:
                    grouped[key].append(float(row.get("ndvi_mean", row.get("ndvi"))))
            ndvi_monthly = {key: median(values) for key, values in grouped.items()}
            result["rainfall_lag_correlations"] = da.spearman_lag_correlations(
                ndvi_monthly, rainfall, lags=data.get("rainfall_lags", (0, 1, 2, 3))
            )
        result["module"] = "DOTS Observatorio Agregados"
        result["source"] = str(data.get("source") or "no_especificada")[:120]
        return jsonify(result)
    except ValueError as exc:
        return jsonify({"status": "sin_dato", "error": str(exc)}), 400


@dots_agregados_api.post("/serie-sentinel")
def sentinel_series():
    """Usa la serie real ya disponible en vegetation.py (Planetary Computer/Sentinel-2)."""
    data = request.get_json(silent=True) or {}
    try:
        polygon = _polygon(data)
        try:
            days = int(data.get("days", 365))
            scenes = int(data.get("scenes", 10))
        except (TypeError, ValueError):
            raise ValueError("days y scenes deben ser enteros") from None
        if not 30 <= days <= 730:
            raise ValueError("days fuera de rango (30-730)")
        if not 2 <= scenes <= 10:
            raise ValueError("scenes fuera de rango (2-10)")

        import vegetation
        envelope = vegetation.ndvi_open(polygon, days=days, scenes=scenes)
        payload = envelope.get("data") or {}
        valid = [
            {"date": str(row.get("datetime") or "")[:10], "ndvi_mean": row.get("ndvi_mean")}
            for row in payload.get("series", [])
            if row.get("status") == "válida" and row.get("ndvi_mean") is not None
        ]
        if len(valid) < 2:
            return jsonify({
                "status": "sin_dato",
                "error": "Sentinel-2 no devolvió al menos dos escenas válidas para esta ventana.",
                "upstream": payload
            }), 503
        analysis = da.analyze_timeseries(valid)
        return jsonify({
            "status": "recibido",
            "module": "DOTS Observatorio Agregados",
            "source": "Sentinel-2 L2A · Microsoft Planetary Computer",
            "requested_days": days,
            "requested_scenes": scenes,
            "valid_scenes": len(valid),
            "area_ha": payload.get("area_ha"),
            "analysis": analysis,
            "upstream_summary": payload.get("summary"),
            "quality_note": "Sólo escenas válidas según la máscara SCL y el umbral de píxeles despejados del conector existente."
        })
    except PermissionError as exc:
        return jsonify({"status": "sin_credencial", "error": str(exc)}), 409
    except ValueError as exc:
        return jsonify({"status": "sin_dato", "error": str(exc)}), 400
    except Exception as exc:
        return jsonify({
            "status": "sin_dato",
            "error": "No se pudo completar el análisis Sentinel-2.",
            "type": type(exc).__name__
        }), 502
