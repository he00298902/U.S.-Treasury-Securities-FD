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


def _iso(ts) -> str | None:
    """Render a datetime/Timestamp as ISO 8601, None-safe."""
    if ts is None:
        return None
    if hasattr(ts, "isoformat"):
        return ts.isoformat()
    return str(ts)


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


def pmi(months: int) -> list[dict]:
    """ISM PMI manufacturing (NAPMPI) and services (NAPMNMI) over the last N months."""
    mfg_dir = settings.data_dir / "fred" / "NAPMPI"
    svc_dir = settings.data_dir / "fred" / "NAPMNMI"
    mfg_ok = mfg_dir.exists() and any(mfg_dir.glob("*.parquet"))
    svc_ok = svc_dir.exists() and any(svc_dir.glob("*.parquet"))
    if not mfg_ok or not svc_ok:
        # SQL does FULL OUTER JOIN on both; if either glob is empty,
        # DuckDB's read_parquet would throw IOError.
        return []
    sql = f"""
    WITH mfg AS (
        SELECT date, value FROM read_parquet('{_glob("fred", "NAPMPI", "*.parquet")}')
    ),
    svc AS (
        SELECT date, value FROM read_parquet('{_glob("fred", "NAPMNMI", "*.parquet")}')
    ),
    joined AS (
        SELECT COALESCE(m.date, s.date) AS date,
               m.value AS manufacturing,
               s.value AS services
        FROM mfg m FULL OUTER JOIN svc s USING (date)
    )
    SELECT strftime(date, '%Y-%m') AS d,
           round(manufacturing, 2) AS manufacturing,
           round(services, 2)      AS services
    FROM joined
    WHERE date >= (CURRENT_DATE - INTERVAL ({months}) MONTH)
    ORDER BY date
    """
    rows = _con().execute(sql).fetchall()
    return [
        {"date": r[0], "manufacturing": r[1], "services": r[2]}
        for r in rows
    ]


def _fomc_dir() -> Path:
    return settings.data_dir / "fomc"


def _news_dir() -> Path:
    return settings.data_dir / "news"


def _summaries_dir() -> Path:
    return settings.data_dir / "summaries"


def fomc_latest() -> dict | None:
    """Most recent FOMC statement with its Chinese summary if available."""
    fomc_glob = _glob("fomc", "*.parquet")
    if not _fomc_dir().exists() or not any(_fomc_dir().glob("*.parquet")):
        return None
    summary_glob = _glob("summaries", "*.parquet")
    has_summaries = _summaries_dir().exists() and any(_summaries_dir().glob("*.parquet"))
    if has_summaries:
        sql = f"""
        WITH f AS (
            SELECT id, published_at, title, url, text
            FROM read_parquet('{fomc_glob}')
        ),
        s AS (
            SELECT id, summary_zh, model, generated_at
            FROM read_parquet('{summary_glob}')
            WHERE source_kind = 'fomc'
        )
        SELECT f.id, f.published_at, f.title, f.url, f.text,
               s.summary_zh, s.model, s.generated_at
        FROM f LEFT JOIN s USING (id)
        ORDER BY f.published_at DESC
        LIMIT 1
        """
    else:
        sql = f"""
        SELECT id, published_at, title, url, text,
               NULL AS summary_zh, NULL AS model, NULL AS generated_at
        FROM read_parquet('{fomc_glob}')
        ORDER BY published_at DESC
        LIMIT 1
        """
    row = _con().execute(sql).fetchone()
    if not row:
        return None
    return {
        "id": row[0],
        "published_at": _iso(row[1]),
        "title": row[2],
        "url": row[3],
        "text": row[4],
        "summary_zh": row[5],
        "model": row[6],
        "generated_at": _iso(row[7]),
    }


def fomc_list(limit: int) -> list[dict]:
    """List recent FOMC statements (title + date + url), newest first."""
    if not _fomc_dir().exists() or not any(_fomc_dir().glob("*.parquet")):
        return []
    sql = f"""
    SELECT id, published_at, title, url
    FROM read_parquet('{_glob("fomc", "*.parquet")}')
    ORDER BY published_at DESC
    LIMIT {limit}
    """
    rows = _con().execute(sql).fetchall()
    return [
        {"id": r[0], "published_at": _iso(r[1]), "title": r[2], "url": r[3]}
        for r in rows
    ]


def news_recent(days: int) -> list[dict]:
    """Recent news items with their Chinese summary (if generated)."""
    if not _news_dir().exists() or not any(_news_dir().glob("*.parquet")):
        return []
    news_glob = _glob("news", "*.parquet")
    has_summaries = _summaries_dir().exists() and any(_summaries_dir().glob("*.parquet"))
    if has_summaries:
        sql = f"""
        WITH n AS (
            SELECT id, published_at, title, url, summary_en, source
            FROM read_parquet('{news_glob}')
            WHERE published_at >= (CURRENT_TIMESTAMP - INTERVAL {days} DAY)
        ),
        s AS (
            SELECT id, summary_zh
            FROM read_parquet('{_glob("summaries", "*.parquet")}')
            WHERE source_kind = 'news'
        )
        SELECT n.id, n.published_at, n.title, n.url, n.summary_en, n.source, s.summary_zh
        FROM n LEFT JOIN s USING (id)
        ORDER BY n.published_at DESC
        """
    else:
        sql = f"""
        SELECT id, published_at, title, url, summary_en, source, NULL AS summary_zh
        FROM read_parquet('{news_glob}')
        WHERE published_at >= (CURRENT_TIMESTAMP - INTERVAL {days} DAY)
        ORDER BY published_at DESC
        """
    rows = _con().execute(sql).fetchall()
    return [
        {
            "id": r[0],
            "published_at": _iso(r[1]),
            "title": r[2],
            "url": r[3],
            "summary_en": r[4],
            "source": r[5],
            "summary_zh": r[6],
        }
        for r in rows
    ]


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
        parts = rel.split("/")
        if len(parts) >= 3:
            source, series, fname = parts[0], parts[1], "/".join(parts[2:])
        elif len(parts) == 2:
            source, series, fname = parts[0], "", parts[1]
        else:
            source, series, fname = rel, "", ""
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
