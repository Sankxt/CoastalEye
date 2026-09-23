from typing import Optional
from datetime import datetime

from sqlmodel import SQLModel, Field, UniqueConstraint

from app.models.role import HazardType, SeverityLevel
from app.utils.time import utc_now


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

    platform: str = Field(
        default="Twitter/X",
        index=True,
    )

    post_id: str = Field(
        index=True,
    )

    author: Optional[str] = None

    content: str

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

    created_at: datetime = Field(
        default_factory=utc_now,
        index=True,
    )