from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.alert_repository import AlertRepository
from app.repositories.user_repository import UserRepository
from app.models.alert import Alert
from app.models.notification import Notification
from app.schemas.alert import AlertCreate
from app.core.exceptions import ResourceNotFoundException

class AlertService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.alert_repo = AlertRepository(session)
        self.user_repo = UserRepository(session)

    async def issue_alert(self, user_id: int, alert_in: AlertCreate) -> Alert:
        alert = Alert(
            title=alert_in.title,
            description=alert_in.description,
            hazard_type=alert_in.hazard_type,
            severity=alert_in.severity,
            center_latitude=alert_in.center_latitude,
            center_longitude=alert_in.center_longitude,
            radius_km=alert_in.radius_km,
            target_region_name=alert_in.target_region_name,
            created_by_user_id=user_id,
            expires_at=alert_in.expires_at
        )
        saved_alert = await self.alert_repo.create_alert(alert)
        
        # Broadcast notifications to all active users
        users = await self.user_repo.list_all(limit=500)
        for u in users:
            if u.id:
                notif = Notification(
                    user_id=u.id,
                    alert_id=saved_alert.id,
                    title=f"EMERGENCY ALERT: {saved_alert.title}",
                    message=saved_alert.description,
                    channel="IN_APP"
                )
                await self.alert_repo.create_notification(notif)

        return saved_alert

    async def get_active_alerts(self) -> List[Alert]:
        return await self.alert_repo.get_active_alerts()

    async def get_alerts_near(self, lat: float, lon: float) -> List[Alert]:
        return await self.alert_repo.get_active_alerts_near(lat, lon)
