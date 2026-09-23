import os
from pydantic_settings import BaseSettings, SettingsConfigDict
from typing import List
from functools import lru_cache

# Resolve absolute path to .env file in main_backend root
ENV_FILE_PATH = os.path.abspath(
    os.path.join(os.path.dirname(__file__), "..", "..", ".env")
)


class Settings(BaseSettings):
    PROJECT_NAME: str = "CoastalEye Backend"
    API_V1_STR: str = "/api/v1"

    # CORS
    BACKEND_CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:5173",
    ]

    # Database (PostgreSQL + PostGIS)
    DATABASE_URL: str = (
        "postgresql+asyncpg://postgres:postgres@localhost:5432/coastaleye"
    )

    # Redis & Celery
    REDIS_URL: str = "redis://localhost:6379/0"

    # Security / JWT
    SECRET_KEY: str = "super_secret_key_change_me_in_production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days

    # API Keys
    OPEN_METEO_URL: str = "https://api.open-meteo.com/v1"
    NEWS_API_KEY: str = ""

    model_config = SettingsConfigDict(
        env_file=ENV_FILE_PATH if os.path.exists(ENV_FILE_PATH) else ".env",
        case_sensitive=True,
        extra="ignore",
    )


@lru_cache()
def get_settings() -> Settings:
    return Settings()
