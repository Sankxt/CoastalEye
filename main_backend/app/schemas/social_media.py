from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field, field_validator
from app.models.role import HazardType, SeverityLevel


class SocialMediaPostRead(BaseModel):
    id: int
    platform: str
    post_id: str
    author: Optional[str]
    content: Optional[str]
    source_url: Optional[str]
    relevance_score: float
    detected_hazard: Optional[HazardType]
    extracted_location: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    sentiment_score: float
    urgency_score: float
    severity: SeverityLevel
    post_timestamp: Optional[datetime]
    created_at: datetime
    retention_expires_at: datetime
    content_purged_at: Optional[datetime]

    model_config = ConfigDict(from_attributes=True)


class SocialMediaIngest(BaseModel):
    platform: Literal["Bluesky"] = "Bluesky"
    post_id: str = Field(min_length=1, max_length=512)
    author: Optional[str] = Field(default=None, max_length=253)
    content: str = Field(min_length=1, max_length=5000)
    post_timestamp: Optional[datetime] = None

    @field_validator("post_id")
    @classmethod
    def validate_bluesky_uri(cls, value: str) -> str:
        parts = value[5:].split("/") if value.startswith("at://") else []
        if (
            len(parts) != 3
            or not parts[0]
            or parts[1] != "app.bsky.feed.post"
            or not parts[2]
        ):
            raise ValueError("Bluesky post_id must be an AT Protocol URI.")
        return value
