from fastapi import APIRouter, HTTPException, Query

from app import db

router = APIRouter(prefix="/api/fomc", tags=["fomc"])


@router.get("/latest")
def get_latest() -> dict:
    try:
        data = db.fomc_latest()
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"DuckDB error: {exc}") from exc
    if data is None:
        raise HTTPException(
            status_code=503,
            detail="No FOMC parquet found. Materialize `fomc_documents` in Dagster first.",
        )
    return data


@router.get("/list")
def get_list(limit: int = Query(10, ge=1, le=100)) -> list[dict]:
    try:
        return db.fomc_list(limit)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"DuckDB error: {exc}") from exc
