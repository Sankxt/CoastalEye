from datetime import datetime
from typing import Optional

from sqlalchemy import CheckConstraint
from sqlmodel import Field, SQLModel

from app.utils.time import utc_now


class MonitoringLocation(SQLModel, table=True):
    __tablename__ = "monitoring_locations"
    __table_args__ = (
        CheckConstraint(
            "latitude >= -90 AND latitude <= 90",
            name="ck_monitoring_location_latitude",
        ),
        CheckConstraint(
            "longitude >= -180 AND longitude <= 180",
            name="ck_monitoring_location_longitude",
        ),
    )

    user_id: int = Field(
        primary_key=True,
        foreign_key="users.id",
        ondelete="CASCADE",
    )
    latitude: float
    longitude: float
    source: str
    updated_at: datetime = Field(default_factory=utc_now)
