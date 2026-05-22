"""Shared ETL settings. Reads DATA_DIR / USE_REAL_DATA / FRED_API_KEY from .env.

Place a `.env` either in `etl/` or in the project root; both are searched.
"""
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# toy_test_phase_2/etl/fdash_etl/config.py → toy_test_phase_2/
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_DATA_DIR = PROJECT_ROOT / "data"


class EtlSettings(BaseSettings):
    data_dir: Path = DEFAULT_DATA_DIR
    use_real_data: bool = False
    fred_api_key: str = ""
    # OpenAI-compatible LLM endpoint. Default points at vLLM on :8001 (FastAPI uses :8000).
    llm_base_url: str = "http://localhost:8001/v1"
    llm_model: str = "Qwen/Qwen2.5-7B-Instruct-AWQ"
    llm_api_key: str = "EMPTY"  # vLLM accepts any non-empty string

    model_config = SettingsConfigDict(
        env_file=(".env", str(PROJECT_ROOT / ".env")),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )


settings = EtlSettings()
