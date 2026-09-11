from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, desc
from app.models.alert import Alert
from app.models.notification import Notification
from app.utils.time import utc_now
from app.utils.geo import haversine_distance_km

class AlertRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def create_alert(self, alert: Alert) -> Alert:
        self.session.add(alert)
        await self.session.commit()
        await self.session.refresh(alert)
        return alert

    async def get_alert_by_id(self, alert_id: int) -> Optional[Alert]:
        statement = select(Alert).where(Alert.id == alert_id)
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def get_active_alerts(self) -> List[Alert]:
        statement = select(Alert).where(Alert.is_active == True).order_by(desc(Alert.created_at))
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def get_active_alerts_near(self, lat: float, lon: float) -> List[Alert]:
        alerts = await self.get_active_alerts()
        matching = []
        for a in alerts:
            dist = haversine_distance_km(lat, lon, a.center_latitude, a.center_longitude)
            if dist <= a.radius_km:
                matching.append(a)
        return matching

    async def create_notification(self, notification: Notification) -> Notification:
        self.session.add(notification)
        await self.session.commit()
        await self.session.refresh(notification)
        return notification

    async def get_user_notifications(self, user_id: int, limit: int = 50) -> List[Notification]:
        statement = select(Notification).where(Notification.user_id == user_id).order_by(desc(Notification.created_at)).limit(limit)
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def mark_notification_read(self, notification_id: int) -> Optional[Notification]:
        statement = select(Notification).where(Notification.id == notification_id)
        result = await self.session.execute(statement)
        notif = result.scalar_one_or_none()
        if notif:
            notif.is_read = True
            self.session.add(notif)
            await self.session.commit()
            await self.session.refresh(notif)
        return notif
