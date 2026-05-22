"""Parquet I/O helpers — partition by year of the `date` column."""
from __future__ import annotations

from datetime import date
from pathlib import Path

import pandas as pd

from .config import settings


def existing_max_date(source: str, series: str) -> date | None:
    """Latest date already stored on disk for this series, or None if nothing."""
    series_dir = settings.data_dir / source / series
    if not series_dir.exists():
        return None
    files = list(series_dir.glob("*.parquet"))
    if not files:
        return None
    latest = max(files, key=lambda p: int(p.stem))
    df = pd.read_parquet(latest, columns=["date"])
    if df.empty:
        return None
    return df["date"].max().date()


def merge_partitioned(source: str, series: str, new_df: pd.DataFrame) -> list[Path]:
    """Merge `new_df` into {DATA_DIR}/{source}/{series}/{year}.parquet, dedup by date."""
    if "date" not in new_df.columns:
        raise ValueError("DataFrame must have a 'date' column")
    if new_df.empty:
        return []
    written: list[Path] = []
    for year, sub in new_df.groupby(new_df["date"].dt.year):
        target = settings.data_dir / source / series / f"{year}.parquet"
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            old = pd.read_parquet(target)
            combined = pd.concat([old, sub], ignore_index=True)
        else:
            combined = sub
        combined = (
            combined.drop_duplicates(subset=["date"], keep="last")
            .sort_values("date")
            .reset_index(drop=True)
        )
        combined.to_parquet(target, index=False)
        written.append(target)
    return written


def merge_doc_table(
    source: str,
    new_df: pd.DataFrame,
    id_col: str = "id",
    date_col: str = "published_at",
) -> list[Path]:
    """Merge text-row DataFrame into {DATA_DIR}/{source}/{year}-{month}.parquet, dedup by id_col."""
    if id_col not in new_df.columns or date_col not in new_df.columns:
        raise ValueError(f"DataFrame must have '{id_col}' and '{date_col}' columns")
    if new_df.empty:
        return []
    written: list[Path] = []
    ts = pd.to_datetime(new_df[date_col])
    for (year, month), sub in new_df.groupby([ts.dt.year, ts.dt.month]):
        target = settings.data_dir / source / f"{year}-{month:02d}.parquet"
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            old = pd.read_parquet(target)
            combined = pd.concat([old, sub], ignore_index=True)
        else:
            combined = sub
        combined = (
            combined.drop_duplicates(subset=[id_col], keep="last")
            .sort_values(date_col)
            .reset_index(drop=True)
        )
        combined.to_parquet(target, index=False)
        written.append(target)
    return written


def existing_doc_ids(source: str) -> set[str]:
    """Set of all id values already stored across all {source}/*.parquet files."""
    base = settings.data_dir / source
    if not base.exists():
        return set()
    ids: set[str] = set()
    for p in base.glob("*.parquet"):
        try:
            df = pd.read_parquet(p, columns=["id"])
            ids.update(df["id"].astype(str).tolist())
        except Exception:
            continue
    return ids
