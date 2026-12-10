from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import get_settings
from app.repositories.alert_repository import AlertRepository
from app.repositories.monitoring_location_repository import MonitoringLocationRepository
from app.models.alert import Alert
from app.models.notification import Notification
from app.schemas.alert import AlertCreate
from app.utils.geo import haversine_distance_km

class AlertService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.alert_repo = AlertRepository(session)
        self.location_repo = MonitoringLocationRepository(session)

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

        if saved_alert.id is None:
            raise RuntimeError("Created alert is missing its database ID")

        eligible_radius_km = min(
            saved_alert.radius_km,
            get_settings().COASTAL_ALERT_RADIUS_KM,
        )
        locations = await self.location_repo.list_active_citizen_locations()
        for location in locations:
            if (
                haversine_distance_km(
                    location.latitude,
                    location.longitude,
                    saved_alert.center_latitude,
                    saved_alert.center_longitude,
                )
                <= eligible_radius_km
            ):
                notif = Notification(
                    user_id=location.user_id,
                    alert_id=saved_alert.id,
                    title=f"EMERGENCY ALERT: {saved_alert.title}",
                    message=saved_alert.description,
                    channel="IN_APP"
                )
                await self.alert_repo.create_notification(notif)

        return saved_alert

    async def get_active_alerts_for_user(self, user_id: int) -> List[Alert]:
        location = await self.location_repo.get_for_user(user_id)
        if location is None:
            return []

        alerts = await self.alert_repo.get_active_alerts()
        radius_km = get_settings().COASTAL_ALERT_RADIUS_KM
        return [
            alert
            for alert in alerts
            if haversine_distance_km(
                location.latitude,
                location.longitude,
                alert.center_latitude,
                alert.center_longitude,
            )
            <= min(alert.radius_km, radius_km)
        ]
