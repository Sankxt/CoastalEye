from typing import Optional
from datetime import datetime
from sqlalchemy import DateTime
from sqlmodel import SQLModel, Field
from app.models.role import HazardType, SeverityLevel, ReportStatus
from app.utils.time import utc_now_naive

class HazardReport(SQLModel, table=True):
    __tablename__ = "hazard_reports"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    report_number: str = Field(default="", unique=True, index=True)
    user_id: int = Field(foreign_key="users.id", index=True)
    title: str = Field(default="", min_length=3, max_length=160)
    hazard_type: HazardType = Field(index=True)
    severity: SeverityLevel = Field(default=SeverityLevel.MEDIUM)
    description: str = Field(default="")
    
    latitude: float = Field(index=True)
    longitude: float = Field(index=True)
    location_name: Optional[str] = None
    location_accuracy: Optional[float] = None
    incident_datetime: Optional[datetime] = Field(
        default=None,
        sa_type=DateTime(timezone=False),
    )
    
    status: ReportStatus = Field(default=ReportStatus.PENDING, index=True)
    ai_confidence_score: float = Field(default=0.0)
    crowd_confidence_score: float = Field(default=0.0)
    weather_validated: bool = Field(default=False)
    coins_rewarded: int = Field(default=0, description="Coins awarded to reporter upon verification")
    
    moderator_notes: Optional[str] = None
    verified_by_user_id: Optional[int] = Field(default=None, foreign_key="users.id")
    
    created_at: datetime = Field(
        default_factory=utc_now_naive,
        index=True,
        sa_type=DateTime(timezone=False),
    )
    updated_at: datetime = Field(
        default_factory=utc_now_naive,
        sa_type=DateTime(timezone=False),
    )
