from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field
from app.models.role import HazardType, SeverityLevel
from app.utils.time import utc_now

class Alert(SQLModel, table=True):
    __tablename__ = "alerts"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    description: str
    hazard_type: HazardType = Field(index=True)
    severity: SeverityLevel = Field(default=SeverityLevel.HIGH, index=True)
    
    center_latitude: float = Field(index=True)
    center_longitude: float = Field(index=True)
    radius_km: float = Field(default=50.0)
    target_region_name: Optional[str] = None
    
    is_active: bool = Field(default=True, index=True)
    created_by_user_id: Optional[int] = Field(default=None, foreign_key="users.id")
    
    created_at: datetime = Field(default_factory=utc_now, index=True)
    expires_at: Optional[datetime] = None
