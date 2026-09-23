from typing import Optional, List
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, desc

from app.models.hazard_event import HazardEvent
from app.models.role import HazardType


class HazardEventRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_event(self, event: HazardEvent) -> HazardEvent:
        self.session.add(event)
        await self.session.commit()
        await self.session.refresh(event)
        return event

    async def get_event(self, event_id: int) -> Optional[HazardEvent]:
        statement = select(HazardEvent).where(HazardEvent.id == event_id)

        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def get_recent_events(
        self, hazard_type: Optional[HazardType] = None, limit: int = 50
    ) -> List[HazardEvent]:

        statement = select(HazardEvent).order_by(desc(HazardEvent.last_updated))

        if hazard_type:
            statement = statement.where(HazardEvent.hazard_type == hazard_type)

        statement = statement.limit(limit)

        result = await self.session.execute(statement)

        return list(result.scalars().all())

    async def find_nearby_events(
        self,
        hazard_type: HazardType,
        latitude: float,
        longitude: float,
        time_from: datetime,
        time_to: datetime,
    ) -> List[HazardEvent]:

        statement = select(HazardEvent).where(
            HazardEvent.hazard_type == hazard_type,
            HazardEvent.latitude.between(latitude - 0.05, latitude + 0.05),
            HazardEvent.longitude.between(longitude - 0.05, longitude + 0.05),
            HazardEvent.last_updated >= time_from,
            HazardEvent.last_updated <= time_to,
        )

        result = await self.session.execute(statement)

        return list(result.scalars().all())

    async def update_event(self, event: HazardEvent) -> HazardEvent:

        self.session.add(event)

        await self.session.commit()

        await self.session.refresh(event)

        return event
