"""Source-specific fetchers. Mock by default; real FRED when USE_REAL_DATA=1."""
from __future__ import annotations

import math
import random
from datetime import date, timedelta

import pandas as pd

from .config import settings
from .io import existing_max_date

YIELD_SERIES = [
    "DGS1MO", "DGS3MO", "DGS6MO", "DGS1", "DGS2", "DGS3",
    "DGS5", "DGS7", "DGS10", "DGS20", "DGS30",
]
YIELD_BASE = {
    "DGS1MO": 4.5, "DGS3MO": 4.4, "DGS6MO": 4.3, "DGS1": 4.2, "DGS2": 4.0,
    "DGS3": 3.95, "DGS5": 4.0, "DGS7": 4.1, "DGS10": 4.2, "DGS20": 4.45, "DGS30": 4.55,
}
INFLATION_SERIES = ["CPIAUCSL", "CPILFESL"]
INFLATION_YOY_START = {"CPIAUCSL": 0.065, "CPILFESL": 0.055}
PMI_SERIES = ["NAPMPI", "NAPMNMI"]  # ISM Manufacturing, ISM Non-Manufacturing
PMI_BASE = {"NAPMPI": 49.5, "NAPMNMI": 52.5}


def _mock_yield(series: str, days: int = 60) -> pd.DataFrame:
    rng = random.Random(hash(series) & 0xFFFF)
    base = YIELD_BASE.get(series, 4.0)
    today = date.today()
    rows = []
    for i in range(days, 0, -1):
        d = today - timedelta(days=i)
        if d.weekday() >= 5:
            continue
        rows.append({"date": pd.Timestamp(d), "series": series, "value": round(base + rng.uniform(-0.05, 0.05), 3)})
    return pd.DataFrame(rows)


def _mock_inflation(series: str, months: int = 72) -> pd.DataFrame:
    rng = random.Random(hash(series) & 0xFFFF)
    today = date.today().replace(day=1)
    start_yoy = INFLATION_YOY_START.get(series, 0.06)
    base = 280.0
    rows = []
    for i in range(months, 0, -1):
        d = (today - timedelta(days=30 * i)).replace(day=1)
        t = (months - i) / months
        yoy = 0.027 + (start_yoy - 0.027) * math.exp(-2.5 * (1 - t))
        monthly = (1 + yoy) ** (1 / 12) - 1
        base *= 1 + monthly + rng.uniform(-0.0008, 0.0008)
        rows.append({"date": pd.Timestamp(d), "series": series, "value": round(base, 3)})
    return pd.DataFrame(rows)


def _mock_pmi(series: str, months: int = 72) -> pd.DataFrame:
    rng = random.Random(hash(series) & 0xFFFF)
    today = date.today().replace(day=1)
    base = PMI_BASE.get(series, 50.0)
    rows = []
    for i in range(months, 0, -1):
        d = (today - timedelta(days=30 * i)).replace(day=1)
        # Slow oscillation around base, +/- 5 points
        wave = math.sin(i / 8.0) * 3.0
        rows.append({
            "date": pd.Timestamp(d),
            "series": series,
            "value": round(base + wave + rng.uniform(-1.0, 1.0), 2),
        })
    return pd.DataFrame(rows)


def _real_fred(series: str, observation_start: date) -> pd.DataFrame:
    from fredapi import Fred

    if not settings.fred_api_key:
        raise RuntimeError("FRED_API_KEY is empty but USE_REAL_DATA=1")
    fred = Fred(api_key=settings.fred_api_key)
    s = fred.get_series(series, observation_start=observation_start.isoformat()).dropna()
    return pd.DataFrame({"date": s.index, "series": series, "value": s.values})


def _incremental_start(series: str, default_lookback_days: int) -> date | None:
    """Where to start fetching: day after disk's latest, or default lookback if empty.

    Returns None if disk already covers today (nothing to fetch)."""
    last = existing_max_date("fred", series)
    if last is None:
        return date.today() - timedelta(days=default_lookback_days)
    obs_start = last + timedelta(days=1)
    return None if obs_start > date.today() else obs_start


def fetch_yield(series: str) -> pd.DataFrame:
    if settings.use_real_data:
        obs_start = _incremental_start(series, default_lookback_days=120)
        if obs_start is None:
            return pd.DataFrame(columns=["date", "series", "value"])
        return _real_fred(series, obs_start)
    return _mock_yield(series)


def fetch_inflation(series: str) -> pd.DataFrame:
    if settings.use_real_data:
        obs_start = _incremental_start(series, default_lookback_days=365 * 7)
        if obs_start is None:
            return pd.DataFrame(columns=["date", "series", "value"])
        return _real_fred(series, obs_start)
    return _mock_inflation(series)


def fetch_pmi(series: str) -> pd.DataFrame:
    if settings.use_real_data:
        obs_start = _incremental_start(series, default_lookback_days=365 * 7)
        if obs_start is None:
            return pd.DataFrame(columns=["date", "series", "value"])
        return _real_fred(series, obs_start)
    return _mock_pmi(series)
