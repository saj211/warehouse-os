from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):

    app_name: str = "WarehouseOS"

    environment: str = "development"

    debug: bool = False

    database_url: str

    celery_broker_url: str = "redis://localhost:6379/0"

    celery_result_backend: str = "redis://localhost:6379/1"

    encryption_key: str = Field(
        min_length=32
    )

    cors_origins: list[str] = []

    token_hours: int = 12
    allow_registration: bool = True

    # AI assistant: any OpenAI-compatible endpoint. Empty = rule-based answers.
    llm_base_url: str = ""
    llm_api_key: str = ""
    llm_model: str = ""

    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore"
    )


settings = Settings()
