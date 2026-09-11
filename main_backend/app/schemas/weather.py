from pydantic import BaseModel
from typing import Optional
from datetime import datetime

class WeatherRead(BaseModel):
    id: int
    timestamp: datetime
    latitude: float
    longitude: float
    location_name: Optional[str]
    temperature: Optional[float]
    humidity: Optional[float]
    pressure: Optional[float]
    wind_speed: Optional[float]
    wind_direction: Optional[float]
    rainfall: Optional[float]
    wave_height: Optional[float]
    wave_period: Optional[float]
    tide_level: Optional[float]

    class Config:
        from_attributes = True

class WeatherTelemetryIngest(BaseModel):
    latitude: float
    longitude: float
    location_name: Optional[str] = None
    temperature: Optional[float] = None
    humidity: Optional[float] = None
    pressure: Optional[float] = None
    wind_speed: Optional[float] = None
    wind_direction: Optional[float] = None
    rainfall: Optional[float] = None
    wave_height: Optional[float] = None
    wave_period: Optional[float] = None
    tide_level: Optional[float] = None
