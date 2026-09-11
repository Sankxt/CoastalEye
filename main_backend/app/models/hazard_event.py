from typing import Optional
from datetime import datetime

from sqlmodel import SQLModel, Field

from app.models.role import HazardType, SeverityLevel
from app.utils.time import utc_now


class HazardEvent(SQLModel, table=True):
    __tablename__ = "hazard_events"

    id: Optional[int] = Field(default=None, primary_key=True)

    # Detected hazard information
    hazard_type: HazardType = Field(index=True)
    severity: SeverityLevel = Field(default=SeverityLevel.MEDIUM, index=True)

    # Event location
    latitude: float = Field(index=True)
    longitude: float = Field(index=True)
    location_name: Optional[str] = None

    # Event confidence
    confidence_score: float = Field(default=0.0, index=True)

    # Number of independent sources supporting this event
    source_count: int = Field(default=0)

    # Human-readable event information
    title: str
    description: Optional[str] = None

    # Event lifecycle
    status: str = Field(default="DETECTED", index=True)

    # Time information
    start_time: Optional[datetime] = None
    last_updated: datetime = Field(default_factory=utc_now)

    created_at: datetime = Field(default_factory=utc_now, index=True)
