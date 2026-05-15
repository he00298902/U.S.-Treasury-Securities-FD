"""Deterministic mock data for the toy test.

Shapes mirror what the real FRED/yfinance sources would return so the
frontend never has to branch on data source.
"""
from __future__ import annotations

import math
import random
from datetime import date, timedelta

TENORS = [
    ("1M", 1 / 12),
    ("3M", 0.25),
    ("6M", 0.5),
    ("1Y", 1),
    ("2Y", 2),
    ("3Y", 3),
    ("5Y", 5),
    ("7Y", 7),
    ("10Y", 10),
    ("20Y", 20),
    ("30Y", 30),
]


def yield_curve() -> list[dict]:
    """Return a snapshot of the UST yield curve (slightly inverted at short end)."""
    rng = random.Random(42)
    base = 4.2
    out = []
    for tenor, years in TENORS:
        # gentle hump: short end higher than belly, then up at long end
        shape = -0.6 * math.log(years + 0.3) + 0.05 * years
        noise = rng.uniform(-0.05, 0.05)
        out.append({"tenor": tenor, "years": years, "yield": round(base + shape + noise, 3)})
    return out


def inflation_history(years: int = 5) -> list[dict]:
    """Return monthly CPI / Core CPI YoY series."""
    rng = random.Random(7)
    months = max(12, years * 12)
    today = date.today().replace(day=1)
    out = []
    for i in range(months, 0, -1):
        d = today - timedelta(days=30 * i)
        d = d.replace(day=1)
        t = (months - i) / months  # 0..1
        # CPI: starts ~6.5, decays to ~2.7 with seasonality
        cpi = 2.7 + 3.8 * math.exp(-3 * t) + 0.15 * math.sin(2 * math.pi * t * 2) + rng.uniform(-0.1, 0.1)
        core = 2.5 + 3.2 * math.exp(-2.5 * t) + 0.1 * math.sin(2 * math.pi * t * 2) + rng.uniform(-0.08, 0.08)
        out.append(
            {
                "date": d.isoformat(),
                "cpi": round(cpi, 2),
                "core_cpi": round(core, 2),
            }
        )
    return out
