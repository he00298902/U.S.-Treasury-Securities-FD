"""Dagster assets that fetch + write parquet partitioned by year."""
from __future__ import annotations

from dagster import AssetExecutionContext, MetadataValue, Output, asset

from .fetchers import (
    INFLATION_SERIES,
    YIELD_SERIES,
    fetch_inflation,
    fetch_yield,
)
from .io import write_partitioned


@asset(
    group_name="fred",
    description="Daily UST yields (DGS1MO..DGS30). One parquet file per series per year.",
)
def yield_series_parquet(context: AssetExecutionContext) -> Output[dict]:
    written: dict[str, int] = {}
    files: list[str] = []
    for sid in YIELD_SERIES:
        df = fetch_yield(sid)
        paths = write_partitioned("fred", sid, df)
        written[sid] = len(df)
        files.extend(str(p) for p in paths)
        context.log.info(f"{sid}: wrote {len(df)} rows to {len(paths)} file(s)")
    return Output(
        value=written,
        metadata={
            "total_rows": sum(written.values()),
            "series_count": len(written),
            "files": MetadataValue.json(files),
        },
    )


@asset(
    group_name="fred",
    description="Monthly CPI levels (CPIAUCSL, CPILFESL). YoY is computed on query.",
)
def inflation_series_parquet(context: AssetExecutionContext) -> Output[dict]:
    written: dict[str, int] = {}
    files: list[str] = []
    for sid in INFLATION_SERIES:
        df = fetch_inflation(sid)
        paths = write_partitioned("fred", sid, df)
        written[sid] = len(df)
        files.extend(str(p) for p in paths)
        context.log.info(f"{sid}: wrote {len(df)} rows to {len(paths)} file(s)")
    return Output(
        value=written,
        metadata={
            "total_rows": sum(written.values()),
            "series_count": len(written),
            "files": MetadataValue.json(files),
        },
    )
