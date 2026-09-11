from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from app.models.role import HazardType, SeverityLevel

class NewsArticleRead(BaseModel):
    id: int
    title: str
    source_publisher: str
    article_url: str
    content_snippet: str
    detected_hazard: Optional[HazardType]
    extracted_location: Optional[str]
    latitude: Optional[float]
    longitude: Optional[float]
    urgency_score: float
    severity: SeverityLevel
    is_breaking: bool
    published_at: Optional[datetime]
    created_at: datetime

    class Config:
        from_attributes = True

class NewsArticleCreate(BaseModel):
    title: str
    source_publisher: str
    article_url: str
    content_snippet: str
    published_at: Optional[datetime] = None
