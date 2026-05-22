"""Deprecated in Phase 2. The mock generator lives in app/seed.py and writes parquet.

Kept as a thin shim so accidental imports from Phase 1 code surface a clear error.
"""
raise ImportError(
    "mock_data is gone in Phase 2 — use `python -m app.seed` to write parquet, "
    "and query via DuckDB through app.db"
)
