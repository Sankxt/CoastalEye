
from typing import Optional

from sqlalchemy import CheckConstraint
from datetime import datetime
from sqlalchemy import DateTime
from sqlmodel import SQLModel, Field

from app.models.role import HazardType, SeverityLevel
from app.utils.time import utc_now_naive


class HazardEvent(SQLModel, table=True):
    __tablename__ = "hazard_events"

    __table_args__ = (
        CheckConstraint(
            "latitude >= -90 AND latitude <= 90",
            name="ck_hazard_event_latitude",
        ),
        CheckConstraint(
            "longitude >= -180 AND longitude <= 180",
            name="ck_hazard_event_longitude",
        ),
        CheckConstraint(
            "confidence_score >= 0 AND confidence_score <= 1",
            name="ck_hazard_event_confidence",
        ),
        CheckConstraint(
            "source_count >= 0",
            name="ck_hazard_event_source_count",
        ),
    )

    # Primary key
    id: Optional[int] = Field(
        default=None,
        primary_key=True,
    )

    # Detected hazard information
    hazard_type: HazardType = Field(index=True)

    severity: SeverityLevel = Field(
        default=SeverityLevel.MEDIUM,
        index=True,
    )

    # Event location
    latitude: float = Field(index=True)
    longitude: float = Field(index=True)
    location_name: Optional[str] = Field(default=None)

    # Evidence support score: 0.0 to 1.0
    confidence_score: float = Field(
        default=0.0,
        index=True,
    )

    # Number of attached evidence sources
    source_count: int = Field(default=0)

    # Human-readable event information
    title: str
    description: Optional[str] = Field(default=None)

    # Event lifecycle
    status: str = Field(
        default="DETECTED",
        index=True,
    )

    # Time information
    start_time: Optional[datetime] = Field(
        default=None,
        sa_type=DateTime(timezone=False),
    )

    last_updated: datetime = Field(
        default_factory=utc_now_naive,
        sa_type=DateTime(timezone=False),
    )

    created_at: datetime = Field(
        default_factory=utc_now_naive,
        index=True,
        sa_type=DateTime(timezone=False),
    )
