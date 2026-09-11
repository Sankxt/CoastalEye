from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class CycloneTrackRead(BaseModel):
    id: int
    cyclone_id: str
    name: str
    timestamp: datetime
    latitude: float
    longitude: float
    max_wind_speed_knots: float
    central_pressure_hpa: float
    category: str
    movement_speed_kmh: Optional[float]
    movement_direction_deg: Optional[float]
    is_forecast_point: bool

    class Config:
        from_attributes = True

class CycloneTrackCreate(BaseModel):
    cyclone_id: str
    name: str
    timestamp: Optional[datetime] = None
    latitude: float
    longitude: float
    max_wind_speed_knots: float
    central_pressure_hpa: float
    category: str
    movement_speed_kmh: Optional[float] = None
    movement_direction_deg: Optional[float] = None
    is_forecast_point: bool = False
