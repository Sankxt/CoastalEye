from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.models.role import HazardType, SeverityLevel

class SocialMediaPostRead(BaseModel):
    id: int
    platform: str
    post_id: str
    author: Optional[str]
    content: str
    detected_hazard: Optional[HazardType]
    extracted_location: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    sentiment_score: float
    urgency_score: float
    severity: SeverityLevel
    post_timestamp: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True

class SocialMediaIngest(BaseModel):
    platform: str = "Twitter/X"
    post_id: str
    author: Optional[str] = None
    content: str
    post_timestamp: Optional[datetime] = None
