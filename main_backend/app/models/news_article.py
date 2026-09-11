from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field
from app.models.role import HazardType, SeverityLevel
from app.utils.time import utc_now

class NewsArticle(SQLModel, table=True):
    __tablename__ = "news_articles"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    source_publisher: str = Field(index=True)
    article_url: str = Field(unique=True, index=True)
    content_snippet: str
    
    detected_hazard: Optional[HazardType] = Field(default=None, index=True)
    extracted_location: Optional[str] = None
    latitude: Optional[float] = Field(default=None, index=True)
    longitude: Optional[float] = Field(default=None, index=True)
    
    urgency_score: float = Field(default=0.0)
    severity: SeverityLevel = Field(default=SeverityLevel.LOW)
    is_breaking: bool = Field(default=False, index=True)
    
    published_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=utc_now, index=True)
