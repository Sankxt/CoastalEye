from typing import Optional
from datetime import datetime
from sqlalchemy import DateTime
from sqlmodel import SQLModel, Field
from app.utils.time import utc_now_naive

class ReportMedia(SQLModel, table=True):
    __tablename__ = "report_media"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    report_id: int = Field(foreign_key="hazard_reports.id", index=True)
    storage_key: str = Field(default="")
    original_filename: str = Field(default="")
    mime_type: str = Field(default="")
    file_size: int = Field(default=0)
    media_url: str
    media_type: str = Field(default="image") # image, video
    file_hash: Optional[str] = None # sha256
    perceptual_hash: Optional[str] = None # dHash
    cv_labels: Optional[str] = None # JSON string of detected labels and confidences
    is_duplicate: bool = Field(default=False)
    created_at: datetime = Field(
        default_factory=utc_now_naive,
        sa_type=DateTime(timezone=False),
    )
