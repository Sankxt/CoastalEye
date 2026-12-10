from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.alert_repository import AlertRepository
from app.models.notification import Notification

class NotificationService:
    def __init__(self, session: AsyncSession):
        self.alert_repo = AlertRepository(session)

    async def get_user_notifications(self, user_id: int) -> List[Notification]:
        return await self.alert_repo.get_user_notifications(user_id)

    async def mark_as_read(
        self,
        notification_id: int,
        user_id: int,
    ) -> Optional[Notification]:
        return await self.alert_repo.mark_user_notification_read(
            notification_id,
            user_id,
        )
