"""Pruebas offline de DOTS Observatorio Agregados; no requieren tokens ni llamadas externas."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import dots_agregados as da


LOT = [
    [-28.5010, -59.0010],
    [-28.5010, -58.9990],
    [-28.4990, -58.9990],
    [-28.4990, -59.0010],
]


def pixels():
    return [
        {"lat": -28.50080, "lon": -59.00080, "ndvi": 0.72, "scl": 4, "ndmi": 0.18},
        {"lat": -28.50080, "lon": -59.00070, "ndvi": 0.70, "scl": 4, "ndmi": 0.16},
        {"lat": -28.50060, "lon": -59.00080, "ndvi": 0.22, "scl": 5, "ndmi": -0.02},
        {"lat": -28.50060, "lon": -59.00070, "ndvi": 0.25, "scl": 5, "ndmi": -0.01},
        {"lat": -28.50040, "lon": -59.00060, "ndvi": 0.80, "scl": 8},  # nube: excluir
        {"lat": -28.50200, "lon": -59.00060, "ndvi": 0.90, "scl": 4},  # fuera del lote
    ]


def test_aggregate_filters_cloud_and_outside_and_reports_correct_area():
    result = da.aggregate_pixels(LOT, pixels(), pixel_size_m=10, grid_size_m=100, source="Sentinel-2 L2A")
    assert result["valid_pixels"] == 4
    assert result["quality"]["rejected"]["mascara_scl"] == 1
    assert result["quality"]["rejected"]["fuera_del_lote"] == 1
    assert result["observed_area_ha"] == 0.04
    assert result["grid_size_m"] == 100
    assert result["pixels_per_full_cell_max"] == 100
    assert result["failure_detection"]["potential_underperformance_pixels"] >= 2
    assert "no diagnostica" in result["failure_detection"]["interpretation"]


def test_duplicate_pixel_centres_are_not_counted_twice():
    sample = pixels()[:1] + pixels()[:1]
    result = da.aggregate_pixels(LOT, sample, pixel_size_m=10, grid_size_m=100)
    assert result["valid_pixels"] == 1
    assert result["quality"]["rejected"]["pixel_duplicado"] == 1


def test_no_valid_pixels_fails_instead_of_returning_zero():
    cloud_only = [{"lat": -28.5008, "lon": -59.0008, "ndvi": 0.7, "scl": 9}]
    try:
        da.aggregate_pixels(LOT, cloud_only)
    except ValueError as exc:
        assert "No quedaron píxeles válidos" in str(exc)
    else:
        raise AssertionError("La máscara no debe convertir escenas sin datos en NDVI cero")


def test_time_series_marks_outlier_and_calculates_velocity():
    rows = [
        {"date": "2026-01-01", "ndvi_mean": 0.40},
        {"date": "2026-01-11", "ndvi_mean": 0.42},
        {"date": "2026-01-21", "ndvi_mean": 0.41},
        {"date": "2026-01-31", "ndvi_mean": 0.43},
        {"date": "2026-02-10", "ndvi_mean": 0.42},
        {"date": "2026-02-20", "ndvi_mean": 0.90},
        {"date": "2026-03-02", "ndvi_mean": 0.44},
    ]
    result = da.analyze_timeseries(rows)
    assert result["summary"]["n"] == 7
    assert result["observations"][-1]["velocity_ndvi_per_day"] is not None
    assert any(row["outlier"] for row in result["observations"])
    assert result["summary"]["historical_baseline_available"] is True


def test_series_rejects_bad_ndvi_and_invalid_polygon():
    try:
        da.analyze_timeseries([{"date": "2026-01-01", "ndvi": 2}, {"date": "2026-01-02", "ndvi": 0.2}])
    except ValueError as exc:
        assert "NDVI fuera" in str(exc)
    else:
        raise AssertionError("NDVI fuera de rango debe rechazarse")
    try:
        da.validate_polygon([[0, 0], [1, 1]])
    except ValueError:
        pass
    else:
        raise AssertionError("Polígono inválido debe rechazarse")


def test_spearman_rainfall_lags():
    ndvi = {f"2026-{m:02d}": float(m) for m in range(1, 7)}
    rain = {f"2026-{m:02d}": float(m) for m in range(1, 7)}
    result = da.spearman_lag_correlations(ndvi, rain, lags=(0, 1))
    assert result["0"]["spearman_r"] == 1.0
    assert result["1"]["n"] == 5
