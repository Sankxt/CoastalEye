from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field
from app.models.role import HazardType
from app.utils.time import utc_now

class ModelRegistry(SQLModel, table=True):
    __tablename__ = "model_registry"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    model_name: str = Field(index=True)
    version: str = Field(index=True)
    hazard_type: HazardType = Field(index=True)
    
    accuracy: float = Field(default=0.0)
    precision: float = Field(default=0.0)
    recall: float = Field(default=0.0)
    f1_score: float = Field(default=0.0)
    
    model_path: str
    is_active: bool = Field(default=True, index=True)
    trained_at: datetime = Field(default_factory=utc_now)
