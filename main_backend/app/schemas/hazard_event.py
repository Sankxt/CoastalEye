from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime

from app.models.role import HazardType, SeverityLevel

# ============================================================
# REPORT MEDIA
# ============================================================


class EventSourceMediaRead(BaseModel):
    """
    Media attached to a hazard report that is being used
    as an evidence source for a hazard event.
    """

    id: int
    media_url: str
    media_type: str
    is_duplicate: bool
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================
# EVENT SOURCE
# ============================================================


class EventSourceRead(BaseModel):
    """
    Evidence source attached to a hazard event.

    A source can represent:
    - HAZARD_REPORT
    - SOCIAL_MEDIA
    - Other evidence sources

    For HAZARD_REPORT sources, the media field contains
    uploaded images/videos associated with that report.
    """

    id: int
    event_id: int
    source_type: str
    source_id: int

    confidence_score: float

    evidence_note: Optional[str]

    created_at: datetime

    # --------------------------------------------------------
    # MEDIA
    # --------------------------------------------------------
    #
    # For HAZARD_REPORT:
    #   media = uploaded report images/videos
    #
    # For SOCIAL_MEDIA:
    #   media will normally be an empty list.
    #
    media: List[EventSourceMediaRead] = Field(default_factory=list)

    class Config:
        from_attributes = True


# ============================================================
# HAZARD EVENT
# ============================================================


class HazardEventRead(BaseModel):
    """
    Public representation of a correlated hazard event.
    """

    id: int

    hazard_type: HazardType
    severity: SeverityLevel

    latitude: float = Field(..., ge=-90.0, le=90.0)

    longitude: float = Field(..., ge=-180.0, le=180.0)

    location_name: Optional[str]

    confidence_score: float
    source_count: int

    title: str
    description: Optional[str]

    status: str

    start_time: Optional[datetime]

    last_updated: datetime
    created_at: datetime

    class Config:
        from_attributes = True


# ============================================================
# HAZARD EVENT DETAIL
# ============================================================


class HazardEventDetailRead(HazardEventRead):
    """
    Detailed hazard event representation.

    Includes all evidence sources and their associated
    uploaded media.
    """

    sources: List[EventSourceRead] = Field(default_factory=list)


# ============================================================
# HAZARD EVENT MODERATION
# ============================================================


class HazardEventModerationUpdate(BaseModel):
    """
    Data sent by a moderator when changing the status
    of a hazard event.
    """

    status: str

    moderator_notes: Optional[str] = None
