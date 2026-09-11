from fastapi import APIRouter, Depends, Query
from typing import Optional, List, Dict, Any
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_session
from app.services.hazard_service import HazardService
from app.models.role import HazardType

router = APIRouter(prefix="/hazards", tags=["Live Hazards"])

@router.get("/geojson")
async def get_live_hazard_map(
    hazard_type: Optional[HazardType] = None,
    session: AsyncSession = Depends(get_session)
):
    """Retrieve GeoJSON FeatureCollection of all active verified hazards for the live map."""
    service = HazardService(session)
    return await service.get_live_hazard_geojson(hazard_type=hazard_type)

@router.get("/nearby")
async def get_nearby_hazards(
    latitude: float = Query(..., ge=-90.0, le=90.0),
    longitude: float = Query(..., ge=-180.0, le=180.0),
    radius_km: float = Query(50.0, gt=0, le=500.0),
    session: AsyncSession = Depends(get_session)
):
    """Get active verified hazards within a radius (in km) around coordinates."""
    service = HazardService(session)
    return await service.get_nearby_hazards(latitude, longitude, radius_km)
