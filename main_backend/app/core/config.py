import os
from pydantic import Field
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
        "http://127.0.0.1:5173",
    ]

    # Database (PostgreSQL + PostGIS)
    DATABASE_URL: str = (
        "postgresql+asyncpg://postgres:postgres@localhost:5432/coastaleye"
    )

    # Redis & Celery
    REDIS_URL: str = "redis://localhost:6379/0"

    # Security / JWT
    SECRET_KEY: str = Field(min_length=32)
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    COASTAL_ALERT_RADIUS_KM: float = Field(default=25.0, gt=0, le=25)
    REPORT_DUPLICATE_RADIUS_KM: float = Field(default=15.0, gt=0, le=500)
    REPORT_DUPLICATE_WINDOW_HOURS: int = Field(default=24, gt=0, le=720)
    REPORT_DUPLICATE_IMAGE_HASH_DISTANCE: int = Field(default=6, ge=0, le=64)
    REPORT_DUPLICATE_TEXT_THRESHOLD: float = Field(default=0.82, ge=0, le=1)
    REPORT_TEMPORAL_MAX_AGE_DAYS: int = Field(default=30, gt=0, le=3650)
    REPORT_VERIFICATION_MAX_RETRIES: int = Field(default=3, gt=0, le=10)
    SOCIAL_MEDIA_RETENTION_DAYS: int = Field(default=30, gt=0, le=3650)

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
