from fastapi import APIRouter, Depends, Query
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_session
from app.services.prediction_service import PredictionService
from app.schemas.prediction import MultiHazardPredictionResponse

router = APIRouter(prefix="/predictions", tags=["AI Disaster Predictions & Risk"])

@router.get("/multi-hazard", response_model=MultiHazardPredictionResponse)
async def get_multi_hazard_predictions(
    latitude: float = Query(..., ge=-90.0, le=90.0),
    longitude: float = Query(..., ge=-180.0, le=180.0),
    location_name: Optional[str] = Query(None),
    refresh_weather: bool = Query(
        default=False,
        description=(
            "Fetch public weather at the nearest fixed coastal checkpoint. "
            "The supplied coordinates are not sent to the provider."
        ),
    ),
    session: AsyncSession = Depends(get_session)
):
    """Return prototype risk estimates and input-data quality for three hazards."""
    service = PredictionService(session)
    return await service.run_multi_hazard_assessment(
        latitude,
        longitude,
        location_name,
        refresh_weather=refresh_weather,
    )
