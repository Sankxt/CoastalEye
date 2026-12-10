from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


class MonitoringLocationUpdate(BaseModel):
    latitude: float = Field(ge=-90.0, le=90.0)
    longitude: float = Field(ge=-180.0, le=180.0)
    source: Literal["GPS", "MANUAL"]


class MonitoringSettingsRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    latitude: Optional[float] = None
    longitude: Optional[float] = None
    source: Optional[str] = None
    updated_at: Optional[datetime] = None
    alert_radius_km: float
