from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.cyclone_repository import CycloneRepository
from app.models.cyclone import CycloneTrack
from app.schemas.cyclone import CycloneTrackCreate
from app.utils.time import utc_now

class CycloneService:
    def __init__(self, session: AsyncSession):
        self.cyclone_repo = CycloneRepository(session)

    async def add_waypoint(self, waypoint_in: CycloneTrackCreate) -> CycloneTrack:
        track = CycloneTrack(
            cyclone_id=waypoint_in.cyclone_id,
            name=waypoint_in.name,
            timestamp=waypoint_in.timestamp or utc_now(),
            latitude=waypoint_in.latitude,
            longitude=waypoint_in.longitude,
            max_wind_speed_knots=waypoint_in.max_wind_speed_knots,
            central_pressure_hpa=waypoint_in.central_pressure_hpa,
            category=waypoint_in.category,
            movement_speed_kmh=waypoint_in.movement_speed_kmh,
            movement_direction_deg=waypoint_in.movement_direction_deg,
            is_forecast_point=waypoint_in.is_forecast_point
        )
        return await self.cyclone_repo.add_track_point(track)

    async def get_active_cyclone_ids(self) -> List[str]:
        return await self.cyclone_repo.get_active_cyclones()

    async def get_cyclone_trajectory(self, cyclone_id: str) -> List[CycloneTrack]:
        return await self.cyclone_repo.get_tracks_by_cyclone(cyclone_id)
