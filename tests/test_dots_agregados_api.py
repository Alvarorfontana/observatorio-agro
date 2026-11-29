import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from flask import Flask

import vegetation
from dots_agregados_api import dots_agregados_api


LOT = [[-28.51, -59.05], [-28.51, -59.03], [-28.49, -59.03], [-28.49, -59.05]]


def client():
    app = Flask(__name__)
    app.register_blueprint(dots_agregados_api)
    return app.test_client()


def test_health_reports_real_pixel_requirement():
    response = client().get("/api/dots/health")
    assert response.status_code == 200
    assert response.json["pixel_source_required"] is True


def test_aggregate_endpoint_returns_400_for_missing_pixels():
    response = client().post("/api/dots/agregados", json={"polygon": LOT, "pixels": []})
    assert response.status_code == 400
    assert response.json["status"] == "sin_dato"


def test_sentinel_series_reuses_existing_provider(monkeypatch):
    rows = [
        {"datetime": f"2026-01-{day:02d}T12:00:00Z", "status": "válida", "ndvi_mean": value}
        for day, value in ((1, .40), (11, .42), (21, .41), (31, .43), (10, .44), (20, .45))
    ]
    monkeypatch.setattr(vegetation, "ndvi_open", lambda *a, **k: {
        "data": {"series": rows, "area_ha": 12.5}
    })
    response = client().post("/api/dots/serie-sentinel", json={"polygon": LOT, "days": 365, "scenes": 10})
    assert response.status_code == 200
    assert response.json["source"] == "Sentinel-2 L2A · Microsoft Planetary Computer"
    assert response.json["valid_scenes"] == 6
    assert response.json["analysis"]["summary"]["historical_baseline_available"] is True


def test_sentinel_series_rejects_invalid_window():
    response = client().post("/api/dots/serie-sentinel", json={"polygon": LOT, "days": 9999})
    assert response.status_code == 400



def test_series_endpoint_adds_optional_rainfall_lag_correlations():
    observations = [
        {"date": f"2026-{month:02d}-15", "ndvi_mean": month / 10}
        for month in range(1, 7)
    ]
    rainfall = {f"2026-{month:02d}": float(month) for month in range(1, 7)}
    response = client().post("/api/dots/serie", json={
        "observations": observations,
        "rainfall_monthly": rainfall,
        "rainfall_lags": [0, 1]
    })
    assert response.status_code == 200
    assert response.json["rainfall_lag_correlations"]["0"]["spearman_r"] == 1.0
    assert response.json["rainfall_lag_correlations"]["1"]["n"] == 5
