from fastapi import APIRouter, HTTPException, Query

from app import mock_data
from app.config import settings

router = APIRouter(prefix="/api/inflation", tags=["inflation"])


@router.get("")
def get_inflation(years: int = Query(5, ge=1, le=20)) -> list[dict]:
    if settings.use_real_data:
        try:
            from app.sources import fred
            
            return fred.inflation_real(years)
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"FRED error: {exc}") from exc
    return mock_data.inflation_history(years)
