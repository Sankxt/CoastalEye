from pydantic import BaseModel
from typing import Optional, Dict, Any
from datetime import datetime
from app.models.role import HazardType, RiskLevel

class PredictionResult(BaseModel):
    hazard_type: HazardType
    probability: float # 0.0 - 1.0
    risk_level: RiskLevel
    model_name: str
    model_version: str
    explanation: Optional[Dict[str, Any]] = None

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
