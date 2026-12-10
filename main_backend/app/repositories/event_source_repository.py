
from typing import List, Optional

from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.models.event_source import EventSource


class EventSourceRepository:
    """Database operations for hazard event evidence sources."""

    def __init__(self, session: AsyncSession):
        self.session = session

    # ============================================================
    # ADD EVENT SOURCE
    # ============================================================

    async def add_source(
        self,
        source: EventSource,
    ) -> EventSource:
        """Add an evidence source to the current transaction."""

        self.session.add(source)
        await self.session.flush()

        return source

    # ============================================================
    # GET SOURCES FOR AN EVENT
    # ============================================================

    async def get_event_sources(
        self,
        event_id: int,
    ) -> List[EventSource]:
        """Return all evidence sources attached to an event."""

        if event_id <= 0:
            return []

        statement = (
            select(EventSource)
            .where(EventSource.event_id == event_id)
            .order_by(EventSource.id.asc())
        )

        result = await self.session.execute(statement)

        return list(result.scalars().all())

    # ============================================================
    # GET A SPECIFIC SOURCE
    # ============================================================

    async def get_source(
        self,
        event_id: int,
        source_type: str,
        source_id: int,
    ) -> Optional[EventSource]:
        """
        Find a source by event ID, source type, and original source ID.
        """

        if event_id <= 0 or source_id <= 0 or not source_type:
            return None

        statement = select(EventSource).where(
            EventSource.event_id == event_id,
            EventSource.source_type == source_type,
            EventSource.source_id == source_id,
        )

        result = await self.session.execute(statement)

        return result.scalar_one_or_none()

    # ============================================================
    # COUNT EVENT SOURCES
    # ============================================================

    async def count_event_sources(
        self,
        event_id: int,
    ) -> int:
        """Count evidence sources attached to an event."""

        if event_id <= 0:
            return 0

        statement = (
            select(func.count())
            .select_from(EventSource)
            .where(EventSource.event_id == event_id)
        )

        result = await self.session.execute(statement)

        return result.scalar_one()
