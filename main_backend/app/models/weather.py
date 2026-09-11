from typing import Optional
from datetime import datetime
from sqlmodel import SQLModel, Field
from app.utils.time import utc_now

class WeatherData(SQLModel, table=True):
    __tablename__ = "weather_data"
    
    id: Optional[int] = Field(default=None, primary_key=True)
    timestamp: datetime = Field(default_factory=utc_now, index=True)
    latitude: float = Field(index=True)
    longitude: float = Field(index=True)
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
