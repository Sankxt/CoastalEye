from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.models.event_source import EventSource


class EventSourceRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add_source(
        self,
        source: EventSource,
    ) -> EventSource:

        self.session.add(source)

        await self.session.commit()

        await self.session.refresh(source)

        return source

    async def get_event_sources(
        self,
        event_id: int,
    ) -> List[EventSource]:

        statement = select(EventSource).where(EventSource.event_id == event_id)

        result = await self.session.execute(statement)

        return list(result.scalars().all())

    async def get_source(
        self,
        event_id: int,
        source_type: str,
        source_id: int,
    ) -> Optional[EventSource]:

        statement = select(EventSource).where(
            EventSource.event_id == event_id,
            EventSource.source_type == source_type,
            EventSource.source_id == source_id,
        )

        result = await self.session.execute(statement)

        return result.scalar_one_or_none()

    async def count_event_sources(
        self,
        event_id: int,
    ) -> int:

        sources = await self.get_event_sources(event_id)

        return len(sources)
