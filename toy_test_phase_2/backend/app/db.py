"""DuckDB query layer over parquet files written by the ETL."""
from __future__ import annotations

from pathlib import Path

import duckdb

from app.config import settings

YIELD_TENORS = [
    ("1M", 1 / 12, "DGS1MO"),
    ("3M", 0.25, "DGS3MO"),
    ("6M", 0.5, "DGS6MO"),
    ("1Y", 1, "DGS1"),
    ("2Y", 2, "DGS2"),
    ("3Y", 3, "DGS3"),
    ("5Y", 5, "DGS5"),
    ("7Y", 7, "DGS7"),
    ("10Y", 10, "DGS10"),
    ("20Y", 20, "DGS20"),
    ("30Y", 30, "DGS30"),
]


def _con() -> duckdb.DuckDBPyConnection:
    return duckdb.connect(":memory:")


def _glob(*parts: str) -> str:
    """Build a parquet glob path that works on Windows for DuckDB."""
    return (settings.data_dir.joinpath(*parts)).as_posix()


def yield_curve() -> list[dict]:
    """Latest value per yield series → yield curve snapshot."""
    sql = f"""
    SELECT series, value
    FROM read_parquet('{_glob("fred", "DGS*", "*.parquet")}')
    QUALIFY ROW_NUMBER() OVER (PARTITION BY series ORDER BY date DESC) = 1
    """
    rows = _con().execute(sql).fetchall()
    by_series = {r[0]: r[1] for r in rows}
    out = []
    for tenor, years, series in YIELD_TENORS:
        v = by_series.get(series)
        if v is None:
            continue
        out.append({"tenor": tenor, "years": years, "yield": round(float(v), 3)})
    return out


def inflation(years: int) -> list[dict]:
    """CPI / Core CPI YoY computed from raw levels via DuckDB."""
    sql = f"""
    WITH cpi AS (
        SELECT date, value AS lvl
        FROM read_parquet('{_glob("fred", "CPIAUCSL", "*.parquet")}')
    ),
    core AS (
        SELECT date, value AS lvl
        FROM read_parquet('{_glob("fred", "CPILFESL", "*.parquet")}')
    ),
    joined AS (
        SELECT c.date, c.lvl AS cpi_lvl, k.lvl AS core_lvl
        FROM cpi c JOIN core k USING (date)
    ),
    yoy AS (
        SELECT
            date,
            (cpi_lvl / LAG(cpi_lvl, 12) OVER (ORDER BY date) - 1) * 100 AS cpi,
            (core_lvl / LAG(core_lvl, 12) OVER (ORDER BY date) - 1) * 100 AS core_cpi
        FROM joined
    )
    SELECT strftime(date, '%Y-%m') AS d,
           round(cpi, 2)       AS cpi,
           round(core_cpi, 2)  AS core_cpi
    FROM yoy
    WHERE cpi IS NOT NULL
      AND date >= (CURRENT_DATE - INTERVAL ({years} * 12) MONTH)
    ORDER BY date
    """
    rows = _con().execute(sql).fetchall()
    return [{"date": r[0], "cpi": r[1], "core_cpi": r[2]} for r in rows]


def etl_status() -> list[dict]:
    """List every parquet file under DATA_DIR with row count + mtime."""
    base: Path = settings.data_dir
    if not base.exists():
        return []
    out = []
    for p in sorted(base.rglob("*.parquet")):
        try:
            n = _con().execute(f"SELECT count(*) FROM read_parquet('{p.as_posix()}')").fetchone()[0]
        except Exception:
            n = -1
        rel = p.relative_to(base).as_posix()
        source, series, fname = rel.split("/", 2) if rel.count("/") >= 2 else (rel, "", "")
        out.append(
            {
                "source": source,
                "series": series,
                "file": fname,
                "rows": int(n),
                "last_modified": p.stat().st_mtime,
            }
        )
    return out
