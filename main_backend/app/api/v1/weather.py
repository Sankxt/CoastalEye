from fastapi import APIRouter, Depends, Query
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_session
from app.services.weather_service import WeatherService
from app.schemas.weather import WeatherRead, WeatherTelemetryIngest

router = APIRouter(prefix="/weather", tags=["Weather & Marine Telemetry"])

@router.post("/telemetry", response_model=WeatherRead)
async def ingest_weather_telemetry(
    data_in: WeatherTelemetryIngest,
    session: AsyncSession = Depends(get_session)
):
    """Ingest weather/marine station telemetry."""
    service = WeatherService(session)
    return await service.ingest_weather(data_in)

@router.get("/current", response_model=Optional[WeatherRead])
async def get_current_weather(
    latitude: float = Query(..., ge=-90.0, le=90.0),
    longitude: float = Query(..., ge=-180.0, le=180.0),
    session: AsyncSession = Depends(get_session)
):
    """Get latest weather observation near coordinates."""
    service = WeatherService(session)
    return await service.get_current_weather(latitude, longitude)
