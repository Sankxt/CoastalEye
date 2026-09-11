from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime
from app.models.role import HazardType, SeverityLevel, ReportStatus

class ReportMediaRead(BaseModel):
    id: int
    media_url: str
    media_type: str
    is_duplicate: bool
    created_at: datetime

    class Config:
        from_attributes = True

class ReportCreate(BaseModel):
    hazard_type: HazardType
    severity: Optional[SeverityLevel] = SeverityLevel.MEDIUM
    description: str
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    location_name: Optional[str] = None

class ReportRead(BaseModel):
    id: int
    user_id: int
    hazard_type: HazardType
    severity: SeverityLevel
    description: str
    latitude: float
    longitude: float
    location_name: Optional[str]
    status: ReportStatus
    ai_confidence_score: float
    crowd_confidence_score: float
    weather_validated: bool
    coins_rewarded: int = 0
    moderator_notes: Optional[str]
    created_at: datetime
    updated_at: datetime
    media: List[ReportMediaRead] = []

    class Config:
        from_attributes = True

class ReportVerificationUpdate(BaseModel):
    status: ReportStatus
    moderator_notes: Optional[str] = None
