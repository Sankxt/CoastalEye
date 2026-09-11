from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field
from app.utils.time import utc_now

class CycloneTrack(SQLModel, table=True):
    __tablename__ = "cyclone_tracks"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    cyclone_id: str = Field(index=True) # e.g. "CYCLONE-BIPARJOY-2023"
    name: str = Field(index=True)
    timestamp: datetime = Field(default_factory=utc_now, index=True)
    
    latitude: float = Field(index=True)
    longitude: float = Field(index=True)
    max_wind_speed_knots: float = Field(default=0.0)
    central_pressure_hpa: float = Field(default=1010.0)
    category: str = Field(default="Depression") # Depression, Deep Depression, Cyclonic Storm, Severe Cyclonic Storm, Very Severe, Super Cyclone
    movement_speed_kmh: Optional[float] = None
    movement_direction_deg: Optional[float] = None
    is_forecast_point: bool = Field(default=False)
