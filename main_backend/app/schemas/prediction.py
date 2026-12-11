from pydantic import BaseModel, Field
from typing import Optional, Dict, Any, List
from datetime import datetime
from app.models.role import HazardType, RiskLevel

class PredictionResult(BaseModel):
    hazard_type: HazardType
    probability: float # 0.0 - 1.0
    risk_level: RiskLevel
    model_name: str
    model_version: str
    explanation: Optional[Dict[str, Any]] = None

class PredictionDataQuality(BaseModel):
    data_source: str
    live_refresh_status: str
    weather_observation_timestamp: Optional[datetime] = None
    ocean_observation_timestamp: Optional[datetime] = None
    weather_observation_age_minutes: Optional[float] = None
    ocean_observation_age_minutes: Optional[float] = None
    checkpoint_name: Optional[str] = None
    checkpoint_distance_km: Optional[float] = None
    used_fallback_inputs: List[str] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)

class MultiHazardPredictionResponse(BaseModel):
    latitude: float
    longitude: float
    location_name: Optional[str] = None
    cyclone_prediction: PredictionResult
    flood_prediction: PredictionResult
    wave_prediction: PredictionResult
    composite_risk_score: float # 0 - 100
    overall_risk_level: RiskLevel
    timestamp: datetime
    data_quality: PredictionDataQuality
    probability_note: str = (
        "Model estimates are not calibrated probabilities or official warnings."
    )

class RiskZoneRead(BaseModel):
    id: int
    zone_name: str
    center_latitude: float
    center_longitude: float
    radius_km: float
    cyclone_risk: float
    flood_risk: float
    wave_risk: float
    composite_risk_score: float
    overall_risk_level: RiskLevel
    active_hazard_count: int
    updated_at: datetime

    class Config:
        from_attributes = True
