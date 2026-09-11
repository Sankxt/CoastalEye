from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field
from app.models.role import RiskLevel
from app.utils.time import utc_now

class RiskZone(SQLModel, table=True):
    __tablename__ = "risk_zones"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    zone_name: str = Field(index=True)
    center_latitude: float = Field(index=True)
    center_longitude: float = Field(index=True)
    radius_km: float = Field(default=25.0)
    
    cyclone_risk: float = Field(default=0.0) # 0 - 100
    flood_risk: float = Field(default=0.0) # 0 - 100
    wave_risk: float = Field(default=0.0) # 0 - 100
    storm_surge_risk: float = Field(default=0.0) # 0 - 100
    
    composite_risk_score: float = Field(default=0.0) # 0 - 100
    overall_risk_level: RiskLevel = Field(default=RiskLevel.LOW)
    
    active_hazard_count: int = Field(default=0)
    updated_at: datetime = Field(default_factory=utc_now, index=True)
