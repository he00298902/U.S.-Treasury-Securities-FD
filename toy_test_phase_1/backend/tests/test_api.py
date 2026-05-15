"""Smoke tests for the toy-test API. Run with: pytest -v"""
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    body = r.json()
    assert body["status"] == "ok"
    assert body["mode"] in {"mock", "real"}


def test_yields_curve_shape():
    r = client.get("/api/yields/curve")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list) and len(data) >= 5
    row = data[0]
    assert {"tenor", "years", "yield"} <= row.keys()
    assert isinstance(row["yield"], (int, float))


def test_inflation_default_years():
    r = client.get("/api/inflation")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list) and len(data) >= 12
    row = data[0]
    assert {"date", "cpi", "core_cpi"} <= row.keys()


def test_inflation_param_validation():
    r = client.get("/api/inflation?years=0")
    assert r.status_code == 422
