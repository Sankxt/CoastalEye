from fastapi import APIRouter, Depends
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_session
from app.services.cyclone_service import CycloneService
from app.schemas.cyclone import CycloneTrackRead, CycloneTrackCreate

router = APIRouter(prefix="/cyclones", tags=["Cyclones"])

@router.get("/active", response_model=List[str])
async def list_active_cyclones(session: AsyncSession = Depends(get_session)):
    """List all active cyclone identifiers."""
    service = CycloneService(session)
    return await service.get_active_cyclone_ids()

@router.get("/{cyclone_id}/track", response_model=List[CycloneTrackRead])
async def get_cyclone_track(cyclone_id: str, session: AsyncSession = Depends(get_session)):
    """Retrieve full track and trajectory for a given cyclone."""
    service = CycloneService(session)
    return await service.get_cyclone_trajectory(cyclone_id)

@router.post("/waypoint", response_model=CycloneTrackRead)
async def add_cyclone_waypoint(
    track_in: CycloneTrackCreate,
    session: AsyncSession = Depends(get_session)
):
    """Add a new tracking waypoint for a cyclone."""
    service = CycloneService(session)
    return await service.add_waypoint(track_in)
