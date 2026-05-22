from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.routers import etl, fomc, inflation, news, pmi, yields

app = FastAPI(title="FDASH toy test (Phase 3)", version="0.3.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {
        "status": "ok",
        "mode": "real" if settings.use_real_data else "mock",
        "data_dir": str(settings.data_dir),
        "data_dir_exists": settings.data_dir.exists(),
    }


app.include_router(yields.router)
app.include_router(inflation.router)
app.include_router(pmi.router)
app.include_router(fomc.router)
app.include_router(news.router)
app.include_router(etl.router)
