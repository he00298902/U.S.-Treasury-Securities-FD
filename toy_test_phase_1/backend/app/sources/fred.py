"""Thin fredapi wrapper used when USE_REAL_DATA=1."""
from __future__ import annotations

from datetime import date, timedelta
from functools import lru_cache

from fredapi import Fred

from app.config import settings
from app.mock_data import TENORS

YIELD_SERIES = {
    "1M": "DGS1MO",
    "3M": "DGS3MO",
    "6M": "DGS6MO",
    "1Y": "DGS1",
    "2Y": "DGS2",
    "3Y": "DGS3",
    "5Y": "DGS5",
    "7Y": "DGS7",
    "10Y": "DGS10",
    "20Y": "DGS20",
    "30Y": "DGS30",
}


@lru_cache(maxsize=1)
def _client() -> Fred:
    if not settings.fred_api_key:
        raise RuntimeError("FRED_API_KEY is empty but USE_REAL_DATA=1")
    return Fred(api_key=settings.fred_api_key)


def latest(series_id: str) -> float | None:
    s = _client().get_series(series_id).dropna()
    if s.empty:
        return None
    return float(s.iloc[-1])


def history(series_id: str, years: int) -> list[tuple[str, float]]:
    start = (date.today() - timedelta(days=365 * years)).isoformat()
    s = _client().get_series(series_id, observation_start=start).dropna()
    return [(idx.date().isoformat(), float(v)) for idx, v in s.items()]


def yield_curve_real() -> list[dict]:
    out = []
    tenor_years = dict(TENORS)
    for tenor, sid in YIELD_SERIES.items():
        val = latest(sid)
        if val is None:
            continue
        out.append({"tenor": tenor, "years": tenor_years[tenor], "yield": round(val, 3)})
    return out


def inflation_real(years: int) -> list[dict]:
    cpi = dict(history("CPIAUCSL", years + 1))
    core = dict(history("CPILFESL", years + 1))
    # turn levels into YoY %
    out = []
    cpi_dates = sorted(cpi.keys())
    for d in cpi_dates:
        prev = _shift_year(d)
        if prev in cpi and prev in core:
            cpi_yoy = (cpi[d] / cpi[prev] - 1) * 100
            core_yoy = (core[d] / core[prev] - 1) * 100
            out.append({"date": d[:7], "cpi": round(cpi_yoy, 2), "core_cpi": round(core_yoy, 2)})
    return out[-years * 12 :]


def _shift_year(iso_date: str) -> str:
    y, m, d = iso_date.split("-")
    return f"{int(y) - 1}-{m}-{d}"
