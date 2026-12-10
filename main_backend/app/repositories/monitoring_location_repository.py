
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select

from app.models.monitoring_location import MonitoringLocation
from app.models.role import UserRole
from app.models.user import User
from app.utils.time import utc_now


class MonitoringLocationRepository:
    """Database operations for citizen monitoring locations."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_for_user(
        self,
        user_id: int,
    ) -> Optional[MonitoringLocation]:
        """Get the monitoring location belonging to a user."""
        statement = select(MonitoringLocation).where(
            MonitoringLocation.user_id == user_id
        )

        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def save(
        self,
        location: MonitoringLocation,
    ) -> MonitoringLocation:
        """Save a monitoring location with a timezone-aware timestamp."""
        location.updated_at = utc_now()

        try:
            saved_location = await self.session.merge(location)
            await self.session.commit()
            await self.session.refresh(saved_location)
            return saved_location
        except Exception:
            await self.session.rollback()
            raise

    async def delete_for_user(self, user_id: int) -> bool:
        """Delete a user's monitoring location."""
        location = await self.get_for_user(user_id)

        if location is None:
            return False

        try:
            await self.session.delete(location)
            await self.session.commit()
            return True
        except Exception:
            await self.session.rollback()
            raise

    async def list_active_citizen_locations(
        self,
    ) -> List[MonitoringLocation]:
        """List monitoring locations belonging to active citizens."""
        statement = (
            select(MonitoringLocation)
            .join(
                User,
                User.id == MonitoringLocation.user_id,
            )
            .where(
                User.is_active.is_(True),
                User.role == UserRole.CITIZEN,
            )
        )

        result = await self.session.execute(statement)
        return list(result.scalars().all())
