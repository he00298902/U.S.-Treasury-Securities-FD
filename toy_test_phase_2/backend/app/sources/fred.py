"""Deprecated in Phase 2. Real FRED fetching now lives in the Dagster ETL
(see `etl/fdash_etl/assets.py`). The backend only queries parquet via DuckDB.
"""
raise ImportError(
    "app.sources.fred is gone in Phase 2 — real fetching moved to etl/fdash_etl/. "
    "The backend should not import fredapi."
)
