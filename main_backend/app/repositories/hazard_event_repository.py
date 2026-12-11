from datetime import datetime
import math
from typing import List, Optional

from sqlalchemy import or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, desc

from app.models.hazard_event import HazardEvent
from app.models.role import HazardType
from app.utils.geo import haversine_distance_km
from app.utils.time import ensure_utc


class HazardEventRepository:
    """Database operations for correlated hazard events."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_event(self, event: HazardEvent) -> HazardEvent:
        """Add a hazard event to the current transaction."""
        self.session.add(event)
        await self.session.flush()
        return event

    async def get_event(self, event_id: int) -> Optional[HazardEvent]:
        """Retrieve one event by its primary key."""
        if event_id <= 0:
            return None

        statement = select(HazardEvent).where(HazardEvent.id == event_id)
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def get_recent_events(
        self,
        hazard_type: Optional[HazardType] = None,
        limit: int = 50,
    ) -> List[HazardEvent]:
        """Return recent events, optionally filtered by hazard type."""
        safe_limit = max(1, min(limit, 100))
        statement = select(HazardEvent)

        if hazard_type is not None:
            statement = statement.where(
                HazardEvent.hazard_type == hazard_type
            )

        statement = (
            statement
            .order_by(desc(HazardEvent.last_updated))
            .limit(safe_limit)
        )
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def get_verified_events_nearby(
        self,
        latitude: float,
        longitude: float,
        radius_km: float,
    ) -> List[HazardEvent]:
        """Find verified events within the requested radius."""
        if radius_km < 0:
            raise ValueError("radius_km must not be negative")

        if not -90 <= latitude <= 90:
            raise ValueError("Latitude must be between -90 and 90")

        if not -180 <= longitude <= 180:
            raise ValueError("Longitude must be between -180 and 180")

        latitude_delta = radius_km / 110.0
        min_latitude = max(-90.0, latitude - latitude_delta)
        max_latitude = min(90.0, latitude + latitude_delta)
        max_absolute_latitude = max(abs(min_latitude), abs(max_latitude))

        longitude_delta = min(
            180.0,
            radius_km / (
                110.0 * max(
                    abs(math.cos(math.radians(max_absolute_latitude))),
                    1e-6,
                )
            ),
        )

        statement = select(HazardEvent).where(
            HazardEvent.status == "VERIFIED",
            HazardEvent.latitude.between(min_latitude, max_latitude),
        )

        min_longitude = longitude - longitude_delta
        max_longitude = longitude + longitude_delta

        if min_longitude < -180.0:
            statement = statement.where(
                or_(
                    HazardEvent.longitude >= min_longitude + 360.0,
                    HazardEvent.longitude <= max_longitude,
                )
            )
        elif max_longitude > 180.0:
            statement = statement.where(
                or_(
                    HazardEvent.longitude >= min_longitude,
                    HazardEvent.longitude <= max_longitude - 360.0,
                )
            )
        else:
            statement = statement.where(
                HazardEvent.longitude.between(
                    min_longitude,
                    max_longitude,
                )
            )

        statement = statement.order_by(desc(HazardEvent.last_updated))
        result = await self.session.execute(statement)
        candidates = list(result.scalars().all())

        return [
            event for event in candidates
            if haversine_distance_km(
                latitude,
                longitude,
                event.latitude,
                event.longitude,
            ) <= radius_km
        ]

    async def find_nearby_events(
        self,
        hazard_type: HazardType,
        latitude: float,
        longitude: float,
        time_from: datetime,
        time_to: datetime,
        radius_km: Optional[float] = None,
    ) -> List[HazardEvent]:
        """
        Find events of the same hazard type in the requested time window.

        Datetimes are compared and bound as UTC-naive values to match the
        database's timestamp-without-time-zone columns. radius_km is accepted
        for compatibility with callers; the query uses the existing
        coordinate bounding box.
        """
        if not -90 <= latitude <= 90:
            raise ValueError("Latitude must be between -90 and 90")

        if not -180 <= longitude <= 180:
            raise ValueError("Longitude must be between -180 and 180")

        time_from = ensure_utc(time_from).replace(tzinfo=None)
        time_to = ensure_utc(time_to).replace(tzinfo=None)

        if time_from > time_to:
            raise ValueError("time_from must not be after time_to")

        latitude_delta = 0.05
        longitude_delta = 0.05

        min_latitude = max(-90.0, latitude - latitude_delta)
        max_latitude = min(90.0, latitude + latitude_delta)
        min_longitude = max(-180.0, longitude - longitude_delta)
        max_longitude = min(180.0, longitude + longitude_delta)

        statement = select(HazardEvent).where(
            HazardEvent.hazard_type == hazard_type,
            HazardEvent.latitude.between(min_latitude, max_latitude),
            HazardEvent.longitude.between(min_longitude, max_longitude),
            HazardEvent.last_updated >= time_from,
            HazardEvent.last_updated <= time_to,
        ).order_by(desc(HazardEvent.last_updated))

        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def update_event(self, event: HazardEvent) -> HazardEvent:
        """Add event changes to the current transaction."""
        self.session.add(event)
        await self.session.flush()
        return event