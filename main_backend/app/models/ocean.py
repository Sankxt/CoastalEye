from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field
from app.utils.time import utc_now

class OceanData(SQLModel, table=True):
    __tablename__ = "ocean_data"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(default_factory=utc_now, index=True)
    station_id: Optional[str] = Field(default=None, index=True)
    latitude: float = Field(index=True)
    longitude: float = Field(index=True)
    
    sea_surface_temp: Optional[float] = None
    wave_height: Optional[float] = None
    wave_period: Optional[float] = None
    current_velocity: Optional[float] = None
    salinity: Optional[float] = None
