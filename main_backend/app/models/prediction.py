from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field
from app.models.role import HazardType, RiskLevel
from app.utils.time import utc_now

class PredictionRecord(SQLModel, table=True):
    __tablename__ = "predictions"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    hazard_type: HazardType = Field(index=True)
    latitude: float = Field(index=True)
    longitude: float = Field(index=True)
    location_name: Optional[str] = None
    
    probability: float = Field(default=0.0) # 0.0 - 1.0
    risk_level: RiskLevel = Field(default=RiskLevel.LOW)
    model_name: str = Field(default="Ensemble")
    model_version: str = Field(default="v1.0")
    
    features_json: Optional[str] = None # Input features serialized as JSON
    explanation_json: Optional[str] = None # Feature importances or SHAP values
    
    timestamp: datetime = Field(default_factory=utc_now, index=True)
