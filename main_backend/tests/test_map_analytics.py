from datetime import datetime, timedelta, timezone

import pytest

from app.api.deps import get_current_user
from app.main import app
from app.models.alert import Alert
from app.models.hazard_event import HazardEvent
from app.models.hazard_report import HazardReport
from app.models.prediction import PredictionRecord
from app.models.role import (
    HazardType,
    ReportStatus,
    RiskLevel,
    SeverityLevel,
    UserRole,
)
from app.models.user import User
from app.services import map_service
from app.services.map_service import MapService


async def create_user(async_session, email: str, role: UserRole) -> User:
    user = User(email=email, hashed_password="test-hash", role=role)
    async_session.add(user)
    await async_session.commit()
    await async_session.refresh(user)
    return user


@pytest.mark.asyncio
async def test_map_analytics_uses_viewport_data_and_applies_role_privacy(
    async_session,
    monkeypatch,
):
    now = datetime(2026, 12, 11, 12, tzinfo=timezone.utc)
    monkeypatch.setattr(map_service, "utc_now", lambda: now)
    citizen = await create_user(
        async_session,
        "analytics-citizen@example.org",
        UserRole.CITIZEN,
    )
    other_citizen = await create_user(
        async_session,
        "analytics-other@example.org",
        UserRole.CITIZEN,
    )
    authority = await create_user(
        async_session,
        "analytics-authority@example.org",
        UserRole.AUTHORITY,
    )

    async_session.add_all([
        HazardReport(
            report_number="ANALYTICS-OWN",
            user_id=citizen.id,
            title="Pending flood",
            hazard_type=HazardType.COASTAL_FLOOD,
            severity=SeverityLevel.HIGH,
            latitude=18.92,
            longitude=72.83,
            location_name="Citizen coast",
            status=ReportStatus.NEEDS_HUMAN_REVIEW,
            created_at=now.replace(tzinfo=None) - timedelta(hours=2),
        ),
        HazardReport(
            report_number="ANALYTICS-PUBLIC",
            user_id=other_citizen.id,
            title="Verified cyclone",
            hazard_type=HazardType.CYCLONE,
            severity=SeverityLevel.MEDIUM,
            latitude=18.93,
            longitude=72.84,
            location_name="Public coast",
            status=ReportStatus.VERIFIED,
            created_at=now.replace(tzinfo=None) - timedelta(days=1),
        ),
        HazardReport(
            report_number="ANALYTICS-PRIVATE",
            user_id=other_citizen.id,
            title="Private pending report",
            hazard_type=HazardType.HIGH_WAVE,
            severity=SeverityLevel.LOW,
            latitude=18.94,
            longitude=72.85,
            location_name="Private coast",
            status=ReportStatus.PENDING,
            created_at=now.replace(tzinfo=None) - timedelta(hours=1),
        ),
        HazardReport(
            report_number="ANALYTICS-OUTSIDE",
            user_id=other_citizen.id,
            title="Outside viewport",
            hazard_type=HazardType.HIGH_WAVE,
            severity=SeverityLevel.LOW,
            latitude=30.0,
            longitude=80.0,
            status=ReportStatus.VERIFIED,
            created_at=now.replace(tzinfo=None) - timedelta(hours=1),
        ),
        HazardEvent(
            title="Verified wave incident",
            hazard_type=HazardType.HIGH_WAVE,
            severity=SeverityLevel.HIGH,
            latitude=18.92,
            longitude=72.83,
            status="VERIFIED",
            created_at=now.replace(tzinfo=None) - timedelta(hours=3),
        ),
        HazardEvent(
            title="Detected, not verified",
            hazard_type=HazardType.COASTAL_FLOOD,
            severity=SeverityLevel.MEDIUM,
            latitude=18.92,
            longitude=72.83,
            status="DETECTED",
            created_at=now.replace(tzinfo=None) - timedelta(hours=2),
        ),
        PredictionRecord(
            hazard_type=HazardType.CYCLONE,
            latitude=18.92,
            longitude=72.83,
            risk_level=RiskLevel.LOW,
            timestamp=now - timedelta(hours=4),
        ),
        PredictionRecord(
            hazard_type=HazardType.COASTAL_FLOOD,
            latitude=18.92,
            longitude=72.83,
            risk_level=RiskLevel.MODERATE,
            timestamp=now - timedelta(hours=3),
        ),
        PredictionRecord(
            hazard_type=HazardType.HIGH_WAVE,
            latitude=18.92,
            longitude=72.83,
            risk_level=RiskLevel.HIGH,
            timestamp=now - timedelta(hours=2),
        ),
        PredictionRecord(
            hazard_type=HazardType.HIGH_WAVE,
            latitude=18.92,
            longitude=72.83,
            risk_level=RiskLevel.EXTREME,
            timestamp=now - timedelta(hours=1),
        ),
        Alert(
            title="Authorized active alert",
            description="Follow official instructions.",
            hazard_type=HazardType.COASTAL_FLOOD,
            severity=SeverityLevel.HIGH,
            center_latitude=18.92,
            center_longitude=72.83,
            radius_km=20,
            created_by_user_id=authority.id,
            expires_at=now + timedelta(hours=2),
        ),
        Alert(
            title="Citizen-issued alert",
            description="Not an authorized alert.",
            hazard_type=HazardType.COASTAL_FLOOD,
            severity=SeverityLevel.HIGH,
            center_latitude=18.92,
            center_longitude=72.83,
            radius_km=20,
            created_by_user_id=citizen.id,
            expires_at=now + timedelta(hours=2),
        ),
    ])
    await async_session.commit()

    result = await MapService(async_session).get_analytics(
        user=citizen,
        min_lat=18,
        max_lat=20,
        min_lon=72,
        max_lon=74,
    )

    assert len(result.trends) == 7
    assert result.trends[-1].coastal_flood_reports == 1
    assert result.trends[-1].verified_incidents == 1
    assert result.trends[-2].cyclone_reports == 1
    assert result.statistics.total_reports == 2
    assert result.statistics.pending_reports == 1
    assert result.statistics.verified_incidents == 1
    assert result.statistics.active_alerts == 1
    assert result.statistics.flagged_reports is None
    assert result.flagged_reports_available is False
    assert result.risk_distribution.model_dump() == {
        "low": 1,
        "medium": 1,
        "high": 2,
        "total": 4,
    }
    assert {item.hazard_type: item.count for item in result.hazard_distribution} == {
        HazardType.COASTAL_FLOOD: 1,
        HazardType.CYCLONE: 1,
    }
    assert "Private coast" not in {
        item.location_name for item in result.recent_activity
    }


@pytest.mark.asyncio
async def test_map_analytics_reports_empty_data_without_inventing_values(
    async_session,
):
    citizen = await create_user(
        async_session,
        "analytics-empty@example.org",
        UserRole.CITIZEN,
    )

    result = await MapService(async_session).get_analytics(
        user=citizen,
        min_lat=18,
        max_lat=20,
        min_lon=72,
        max_lon=74,
    )

    assert len(result.trends) == 7
    assert all(day.coastal_flood_reports == 0 for day in result.trends)
    assert result.risk_distribution.total == 0
    assert result.hazard_distribution == []
    assert result.statistics.total_reports == 0
    assert result.statistics.verified_incidents == 0
    assert result.statistics.pending_reports == 0
    assert result.statistics.active_alerts == 0
    assert result.recent_activity == []


@pytest.mark.asyncio
async def test_map_analytics_endpoint_requires_authentication(client):
    response = await client.get(
        "/api/v1/map/analytics",
        params={
            "min_lat": 18,
            "max_lat": 20,
            "min_lon": 72,
            "max_lon": 74,
        },
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_map_analytics_endpoint_returns_aggregates_for_authenticated_user(
    client,
    async_session,
    monkeypatch,
):
    citizen = await create_user(
        async_session,
        "analytics-api@example.org",
        UserRole.CITIZEN,
    )
    monkeypatch.setattr(
        map_service,
        "utc_now",
        lambda: datetime(2026, 12, 11, 12, tzinfo=timezone.utc),
    )

    async def current_user_override():
        return citizen

    monkeypatch.setitem(
        app.dependency_overrides,
        get_current_user,
        current_user_override,
    )
    response = await client.get(
        "/api/v1/map/analytics",
        params={
            "min_lat": 18,
            "max_lat": 20,
            "min_lon": 72,
            "max_lon": 74,
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data["trends"]) == 7
    assert data["statistics"]["total_reports"] == 0
    assert data["risk_distribution"]["total"] == 0
    assert data["flagged_reports_available"] is False
