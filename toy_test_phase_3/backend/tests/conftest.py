"""Seed parquet into a temp DATA_DIR before importing the FastAPI app."""
import os
import tempfile

# Set DATA_DIR before app/config.py runs so Settings picks it up
_TMP_DIR = tempfile.mkdtemp(prefix="fdash_p2_test_")
os.environ["DATA_DIR"] = _TMP_DIR


def pytest_configure(config):  # noqa: ARG001
    # Seed mock parquet into the temp dir
    from app.seed import seed_inflation, seed_yields

    seed_yields()
    seed_inflation()
