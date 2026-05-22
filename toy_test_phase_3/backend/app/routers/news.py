from fastapi import APIRouter, HTTPException, Query

from app import db

router = APIRouter(prefix="/api/news", tags=["news"])


@router.get("")
def get_news(days: int = Query(7, ge=1, le=365)) -> list[dict]:
    try:
        return db.news_recent(days)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"DuckDB error: {exc}") from exc
