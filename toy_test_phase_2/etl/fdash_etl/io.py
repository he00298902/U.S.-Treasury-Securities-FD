"""Parquet I/O helpers — partition by year of the `date` column."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from .config import settings


def write_partitioned(source: str, series: str, df: pd.DataFrame) -> list[Path]:
    """Write `df` to {DATA_DIR}/{source}/{series}/{year}.parquet, one file per year."""
    if "date" not in df.columns:
        raise ValueError("DataFrame must have a 'date' column")
    written: list[Path] = []
    for year, sub in df.groupby(df["date"].dt.year):
        target = settings.data_dir / source / series / f"{year}.parquet"
        target.parent.mkdir(parents=True, exist_ok=True)
        sub.sort_values("date").to_parquet(target, index=False)
        written.append(target)
    return written
