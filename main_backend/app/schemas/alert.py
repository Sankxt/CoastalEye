from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
from app.models.role import HazardType, SeverityLevel

class AlertCreate(BaseModel):
    title: str
    description: str
    hazard_type: HazardType
    severity: SeverityLevel = SeverityLevel.HIGH
    center_latitude: float = Field(..., ge=-90.0, le=90.0)
    center_longitude: float = Field(..., ge=-180.0, le=180.0)
    radius_km: float = Field(default=50.0, gt=0)
    target_region_name: Optional[str] = None
    expires_at: Optional[datetime] = None

class AlertRead(BaseModel):
    id: int
    title: str
    description: str
    hazard_type: HazardType
    severity: SeverityLevel
    center_latitude: float
    center_longitude: float
    radius_km: float
    target_region_name: Optional[str]
    is_active: bool
    created_at: datetime
    expires_at: Optional[datetime]

    class Config:
        from_attributes = True

class AlertBroadcastRequest(BaseModel):
    alert_id: int
    channels: list[str] = ["IN_APP", "EMAIL"]
