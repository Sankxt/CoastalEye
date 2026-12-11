from typing import Optional
from datetime import datetime, timedelta
from sqlalchemy import DateTime

from sqlmodel import SQLModel, Field, UniqueConstraint

from app.models.role import HazardType, SeverityLevel
from app.core.config import get_settings
from app.utils.time import utc_now, utc_now_naive


def social_post_retention_deadline() -> datetime:
    return utc_now_naive() + timedelta(
        days=get_settings().SOCIAL_MEDIA_RETENTION_DAYS
    )


class SocialMediaPost(SQLModel, table=True):
    __tablename__ = "social_media_posts"

    __table_args__ = (
        UniqueConstraint(
            "platform",
            "post_id",
            name="uq_social_media_platform_post_id",
        ),
    )

    id: Optional[int] = Field(
        default=None,
        primary_key=True,
    )

    platform: str = Field(default="Bluesky", index=True)

    post_id: str = Field(
        index=True,
    )

    author: Optional[str] = None

    content: Optional[str] = Field(default=None)

    source_url: Optional[str] = None

    relevance_score: float = Field(default=0.0)

    detected_hazard: Optional[HazardType] = Field(
        default=None,
        index=True,
    )

    extracted_location: Optional[str] = None

    latitude: Optional[float] = Field(
        default=None,
        index=True,
    )

    longitude: Optional[float] = Field(
        default=None,
        index=True,
    )

    sentiment_score: float = Field(
        default=0.0,
    )

    urgency_score: float = Field(
        default=0.0,
    )

    severity: SeverityLevel = Field(
        default=SeverityLevel.LOW,
    )

    post_timestamp: Optional[datetime] = None

    retention_expires_at: datetime = Field(
        default_factory=social_post_retention_deadline,
        index=True,
        sa_type=DateTime(timezone=False),
    )

    content_purged_at: Optional[datetime] = Field(
        default=None,
        sa_type=DateTime(timezone=False),
    )

    created_at: datetime = Field(
        default_factory=utc_now,
        index=True,
    )