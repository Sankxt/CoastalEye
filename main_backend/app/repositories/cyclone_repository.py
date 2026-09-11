from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, desc
from app.models.cyclone import CycloneTrack

class CycloneRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add_track_point(self, point: CycloneTrack) -> CycloneTrack:
        self.session.add(point)
        await self.session.commit()
        await self.session.refresh(point)
        return point

    async def get_active_cyclones(self) -> List[str]:
        statement = select(CycloneTrack.cyclone_id).distinct()
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def get_tracks_by_cyclone(self, cyclone_id: str) -> List[CycloneTrack]:
        statement = select(CycloneTrack).where(CycloneTrack.cyclone_id == cyclone_id).order_by(CycloneTrack.timestamp)
        result = await self.session.execute(statement)
        return list(result.scalars().all())
