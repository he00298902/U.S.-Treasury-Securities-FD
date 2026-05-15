from fastapi import APIRouter, HTTPException

from app import mock_data
from app.config import settings

router = APIRouter(prefix="/api/yields", tags=["yields"])


@router.get("/curve")
def get_curve() -> list[dict]:
    if settings.use_real_data:
        try:
            from app.sources import fred

            return fred.yield_curve_real()
        except Exception as exc:
            raise HTTPException(status_code=502, detail=f"FRED error: {exc}") from exc
    return mock_data.yield_curve()
