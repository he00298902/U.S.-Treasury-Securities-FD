"""Smoke tests for Phase 2 API. Run with: pytest -v"""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["data_dir_exists"] is True


def test_yields_curve_from_parquet():
    r = client.get("/api/yields/curve")
    assert r.status_code == 200, r.text
    data = r.json()
    assert len(data) == 11
    tenors = {row["tenor"] for row in data}
    assert {"1M", "2Y", "10Y", "30Y"} <= tenors


def test_inflation_yoy_from_parquet():
    r = client.get("/api/inflation?years=5")
    assert r.status_code == 200, r.text
    data = r.json()
    assert len(data) >= 36
    row = data[-1]
    assert {"date", "cpi", "core_cpi"} <= row.keys()
    assert 0 < row["cpi"] < 15


def test_etl_status_reports_files():
    r = client.get("/api/etl/status")
    assert r.status_code == 200
    body = r.json()
    assert body["file_count"] >= 13
    assert body["total_rows"] > 0


def test_inflation_param_validation():
    r = client.get("/api/inflation?years=0")
    assert r.status_code == 422
