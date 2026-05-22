"""Generate deterministic mock parquet without running Dagster.

Run from backend/ with the venv activated:
    python -m app.seed
"""
from __future__ import annotations

import math
import random
from datetime import date, timedelta
from pathlib import Path

import pandas as pd

from app.config import settings

YIELD_SERIES = {
    "DGS1MO": (1 / 12, 4.5),
    "DGS3MO": (0.25, 4.4),
    "DGS6MO": (0.5, 4.3),
    "DGS1": (1, 4.2),
    "DGS2": (2, 4.0),
    "DGS3": (3, 3.95),
    "DGS5": (5, 4.0),
    "DGS7": (7, 4.1),
    "DGS10": (10, 4.2),
    "DGS20": (20, 4.45),
    "DGS30": (30, 4.55),
}


def _write(source: str, series: str, df: pd.DataFrame) -> Path:
    """Write `df` partitioned by year of `date` column."""
    out: list[Path] = []
    for year, sub in df.groupby(df["date"].dt.year):
        target = settings.data_dir / source / series / f"{year}.parquet"
        target.parent.mkdir(parents=True, exist_ok=True)
        sub.to_parquet(target, index=False)
        out.append(target)
    return out[-1] if out else settings.data_dir / source / series


def seed_yields(days: int = 60) -> int:
    rng = random.Random(42)
    today = date.today()
    total = 0
    for series, (_, base) in YIELD_SERIES.items():
        rows = []
        for i in range(days, 0, -1):
            d = today - timedelta(days=i)
            if d.weekday() >= 5:  # skip weekends (UST market)
                continue
            rows.append(
                {
                    "date": pd.Timestamp(d),
                    "series": series,
                    "value": round(base + rng.uniform(-0.05, 0.05), 3),
                }
            )
        df = pd.DataFrame(rows)
        _write("fred", series, df)
        total += len(df)
    return total


def seed_inflation(months_total: int = 72) -> int:
    """Write raw monthly CPI levels — YoY will be computed by DuckDB."""
    rng = random.Random(7)
    today = date.today().replace(day=1)
    total = 0
    for series, target_yoy_start in [("CPIAUCSL", 0.065), ("CPILFESL", 0.055)]:
        rows = []
        base = 280.0  # arbitrary starting level
        for i in range(months_total, 0, -1):
            d = today - timedelta(days=30 * i)
            d = d.replace(day=1)
            t = (months_total - i) / months_total
            # YoY rate decays from peak to ~2.7%
            yoy = 0.027 + (target_yoy_start - 0.027) * math.exp(-2.5 * (1 - t))
            monthly = (1 + yoy) ** (1 / 12) - 1
            base *= 1 + monthly + rng.uniform(-0.0008, 0.0008)
            rows.append(
                {
                    "date": pd.Timestamp(d),
                    "series": series,
                    "value": round(base, 3),
                }
            )
        df = pd.DataFrame(rows)
        _write("fred", series, df)
        total += len(df)
    return total


def main() -> None:
    print(f"DATA_DIR = {settings.data_dir}")
    y = seed_yields()
    i = seed_inflation()
    print(f"seeded {y} yield rows and {i} inflation rows under {settings.data_dir}")


if __name__ == "__main__":
    main()
