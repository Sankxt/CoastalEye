
from typing import Optional

from datetime import datetime
from sqlalchemy import DateTime, UniqueConstraint
from sqlmodel import Field, SQLModel

from app.utils.time import utc_now_naive


class EventSource(SQLModel, table=True):
    __tablename__ = "event_sources"

    __table_args__ = (
        UniqueConstraint(
            "event_id",
            "source_type",
            "source_id",
            name="uq_event_source_identity",
        ),
    )

    id: Optional[int] = Field(
        default=None,
        primary_key=True,
    )

    # Hazard event supported by this evidence source.
    event_id: int = Field(
        foreign_key="hazard_events.id",
        index=True,
    )

    # Evidence category, e.g. HAZARD_REPORT or SOCIAL_MEDIA.
    source_type: str = Field(index=True)

    # ID of the original report or social-media post.
    source_id: int = Field(index=True)

    # Evidence contribution score, normalized to 0.0–1.0.
    confidence_score: float = Field(default=0.0)

    # Explanation of why the evidence is relevant.
    evidence_note: Optional[str] = Field(default=None)

    created_at: datetime = Field(
        default_factory=utc_now_naive,
        index=True,
        sa_type=DateTime(timezone=False),
    )
