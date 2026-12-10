
from datetime import datetime
from typing import List, Optional, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.models.role import HazardType, SeverityLevel


# ============================================================
# REPORT MEDIA
# ============================================================

class EventSourceMediaRead(BaseModel):
    """Media attached to a citizen report used as event evidence."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    media_url: str
    media_type: str
    is_duplicate: bool
    created_at: datetime


# ============================================================
# EVENT SOURCE
# ============================================================

class EventSourceRead(BaseModel):
    """Evidence source attached to a hazard event."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    event_id: int
    source_type: str
    source_id: int

    confidence_score: float = Field(ge=0.0, le=1.0)
    evidence_note: Optional[str] = None
    created_at: datetime

    # Citizen report media; normally empty for social-media sources.
    media: List[EventSourceMediaRead] = Field(default_factory=list)


# ============================================================
# HAZARD EVENT
# ============================================================

class HazardEventRead(BaseModel):
    """Public representation of a correlated hazard event."""

    model_config = ConfigDict(from_attributes=True)

    id: int

    hazard_type: HazardType
    severity: SeverityLevel

    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    location_name: Optional[str] = None

    confidence_score: float = Field(ge=0.0, le=1.0)
    source_count: int = Field(ge=0)

    title: str
    description: Optional[str] = None

    status: str

    start_time: Optional[datetime] = None
    last_updated: datetime
    created_at: datetime


# ============================================================
# HAZARD EVENT DETAIL
# ============================================================

class HazardEventDetailRead(HazardEventRead):
    """Detailed event representation, including its evidence sources."""

    sources: List[EventSourceRead] = Field(default_factory=list)


# ============================================================
# HAZARD EVENT MODERATION
# ============================================================

class HazardEventModerationUpdate(BaseModel):
    """Data sent by a moderator when changing an event's status."""

    status: Literal[
        "DETECTED",
        "UNDER_REVIEW",
        "VERIFIED",
        "REJECTED",
    ]

    moderator_notes: Optional[str] = Field(
        default=None,
        max_length=2000,
    )

    @field_validator("moderator_notes")
    @classmethod
    def normalize_moderator_notes(
        cls,
        value: Optional[str],
    ) -> Optional[str]:
        if value is None:
            return None

        value = value.strip()

        return value or None
