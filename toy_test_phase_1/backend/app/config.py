from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    use_real_data: bool = True
    fred_api_key: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )


settings = Settings()
