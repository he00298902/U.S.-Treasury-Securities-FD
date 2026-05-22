from fastapi import APIRouter, HTTPException

from app import db

router = APIRouter(prefix="/api/yields", tags=["yields"])


@router.get("/curve")
def get_curve() -> list[dict]:
    try:
        data = db.yield_curve()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"DuckDB error: {exc}") from exc
    if not data:
        raise HTTPException(
            status_code=503,
            detail="No yield parquet found. Run `python -m app.seed` or materialize the Dagster ETL first.",
        )
    return data
