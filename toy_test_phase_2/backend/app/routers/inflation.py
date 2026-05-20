from fastapi import APIRouter, HTTPException, Query

from app import db

router = APIRouter(prefix="/api/inflation", tags=["inflation"])


@router.get("")
def get_inflation(years: int = Query(5, ge=1, le=20)) -> list[dict]:
    try:
        data = db.inflation(years)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"DuckDB error: {exc}") from exc
    if not data:
        raise HTTPException(
            status_code=503,
            detail="No inflation parquet found. Run `python -m app.seed` or materialize the Dagster ETL first.",
        )
    return data
