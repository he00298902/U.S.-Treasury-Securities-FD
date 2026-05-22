from datetime import datetime, timezone

from fastapi import APIRouter

from app import db
from app.config import settings

router = APIRouter(prefix="/api/etl", tags=["etl"])


@router.get("/status")
def status() -> dict:
    rows = db.etl_status()
    for r in rows:
        r["last_modified"] = datetime.fromtimestamp(r["last_modified"], tz=timezone.utc).isoformat()
    return {
        "data_dir": str(settings.data_dir),
        "file_count": len(rows),
        "total_rows": sum(r["rows"] for r in rows if r["rows"] >= 0),
        "files": rows,
    }
