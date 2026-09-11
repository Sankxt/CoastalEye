from typing import Optional
from datetime import datetime

from sqlmodel import SQLModel, Field

from app.utils.time import utc_now


class EventSource(SQLModel, table=True):
    __tablename__ = "event_sources"

    id: Optional[int] = Field(default=None, primary_key=True)

    # Hazard event this source supports
    event_id: int = Field(foreign_key="hazard_events.id", index=True)

    # Type of evidence
    source_type: str = Field(index=True)

    # ID of the original evidence
    source_id: int = Field(index=True)

    # Evidence contribution
    confidence_score: float = Field(default=0.0)

    # Optional description of why this source supports the event
    evidence_note: Optional[str] = None

    created_at: datetime = Field(default_factory=utc_now, index=True)
