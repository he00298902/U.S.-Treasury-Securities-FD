from fastapi import APIRouter, HTTPException, Query

from app import db

router = APIRouter(prefix="/api/pmi", tags=["pmi"])


@router.get("")
def get_pmi(months: int = Query(24, ge=1, le=240)) -> list[dict]:
    try:
        data = db.pmi(months)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"DuckDB error: {exc}") from exc
    if not data:
        raise HTTPException(
            status_code=503,
            detail="No PMI parquet found. Materialize `pmi_series_parquet` in Dagster first.",
        )
    return data
