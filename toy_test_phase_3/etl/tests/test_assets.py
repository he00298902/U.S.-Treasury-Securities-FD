"""ETL asset smoke test — materialize once to a temp dir, verify parquet appears."""
import os
import tempfile

# point DATA_DIR somewhere safe BEFORE importing fdash_etl
_TMP_DIR = tempfile.mkdtemp(prefix="fdash_etl_test_")
os.environ["DATA_DIR"] = _TMP_DIR

from pathlib import Path

import pandas as pd
import pytest
from dagster import materialize

from fdash_etl import assets
from fdash_etl.config import settings


@pytest.fixture(scope="module")
def materialized():
    result = materialize(
        assets=[assets.yield_series_parquet, assets.inflation_series_parquet]
    )
    assert result.success
    return result


def test_parquet_written(materialized):  # noqa: ARG001
    base = Path(settings.data_dir)
    assert base.exists()
    files = list(base.rglob("*.parquet"))
    # 11 yield series + 2 inflation series, possibly split by year
    assert len(files) >= 13


def test_parquet_schema(materialized):  # noqa: ARG001
    base = Path(settings.data_dir)
    f = next(iter(base.rglob("*.parquet")))
    df = pd.read_parquet(f)
    assert {"date", "series", "value"} <= set(df.columns)
    assert len(df) > 0


def test_yields_have_eleven_series(materialized):  # noqa: ARG001
    base = Path(settings.data_dir) / "fred"
    yield_dirs = [p for p in base.iterdir() if p.is_dir() and p.name.startswith("DGS")]
    assert len(yield_dirs) == 11
