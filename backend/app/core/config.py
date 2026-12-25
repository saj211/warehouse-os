from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):

    database_url: str

    app_name: str = "WarehouseOS"

    celery_broker_url: str = (
        "redis://localhost:6379/0"
    )

    celery_result_backend: str = (
        "redis://localhost:6379/1"
    )

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


settings = Settings()
