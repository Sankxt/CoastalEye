import json
from datetime import timedelta

import pytest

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
from app.models.weather import WeatherData
from app.api.deps import get_current_user
from app.main import app
from app.services.map_service import MapService
from app.utils.time import utc_now


async def create_user(async_session, email: str, role: UserRole) -> User:
    user = User(email=email, hashed_password="test-hash", role=role)
    async_session.add(user)
    await async_session.commit()
    await async_session.refresh(user)
    return user


@pytest.mark.asyncio
async def test_citizen_map_layers_are_viewport_limited_and_private_fields_redacted(
    async_session,
):
    citizen = await create_user(
        async_session,
        "citizen-map@example.org",
        UserRole.CITIZEN,
    )
    other_citizen = await create_user(
        async_session,
        "other-citizen-map@example.org",
        UserRole.CITIZEN,
    )
    authority = await create_user(
        async_session,
        "authority-map@example.org",
        UserRole.AUTHORITY,
    )
    async_session.add_all([
        HazardReport(
            report_number="MAP-OWN-001",
            user_id=citizen.id,
            title="My report",
            hazard_type=HazardType.COASTAL_FLOOD,
            severity=SeverityLevel.HIGH,
            description="My private report details",
            latitude=18.92,
            longitude=72.83,
            status=ReportStatus.PENDING,
            ai_confidence_score=0.81,
        ),
        HazardReport(
            report_number="MAP-PUBLIC-001",
            user_id=other_citizen.id,
            title="Private title",
            hazard_type=HazardType.COASTAL_FLOOD,
            severity=SeverityLevel.MEDIUM,
            description="Private citizen details",
            latitude=18.95,
            longitude=72.85,
            status=ReportStatus.VERIFIED,
            ai_confidence_score=0.93,
        ),
        HazardReport(
            report_number="MAP-OUTSIDE-001",
            user_id=other_citizen.id,
            title="Outside viewport",
            hazard_type=HazardType.COASTAL_FLOOD,
            severity=SeverityLevel.LOW,
            description="Not in the current viewport",
            latitude=22.0,
            longitude=75.0,
            status=ReportStatus.VERIFIED,
        ),
        HazardEvent(
            title="Verified incident",
            hazard_type=HazardType.COASTAL_FLOOD,
            severity=SeverityLevel.HIGH,
            latitude=18.93,
            longitude=72.84,
            status="VERIFIED",
            description="Internal reviewer note",
            confidence_score=0.7,
            source_count=2,
        ),
        HazardEvent(
            title="Unverified event",
            hazard_type=HazardType.COASTAL_FLOOD,
            severity=SeverityLevel.MEDIUM,
            latitude=18.94,
            longitude=72.84,
            status="DETECTED",
            confidence_score=0.6,
        ),
        PredictionRecord(
            hazard_type=HazardType.CYCLONE,
            latitude=18.92,
            longitude=72.83,
            probability=0.4,
            risk_level=RiskLevel.MODERATE,
            model_name="Cyclone model",
            model_version="v1",
            features_json=json.dumps({
                "data_source": "STORED_TELEMETRY",
                "weather_observation_timestamp": "2026-12-11T09:00:00",
                "used_fallback_inputs": ["pressure_drop_per_hour"],
                "limitations": ["Prototype estimate only."],
            }),
            explanation_json=json.dumps({"summary": "Prototype estimate"}),
        ),
        WeatherData(
            latitude=18.92,
            longitude=72.83,
            location_name="Mumbai",
            wind_speed=20.0,
        ),
        Alert(
            title="Active alert",
            description="Follow official local instructions.",
            hazard_type=HazardType.COASTAL_FLOOD,
            severity=SeverityLevel.HIGH,
            center_latitude=18.92,
            center_longitude=72.83,
            radius_km=20.0,
            created_by_user_id=authority.id,
            expires_at=utc_now() + timedelta(hours=2),
        ),
    ])
    await async_session.commit()

    layers = await MapService(async_session).get_layers(
        user=citizen,
        min_lat=18.0,
        max_lat=20.0,
        min_lon=72.0,
        max_lon=74.0,
    )

    assert {report.report_number for report in layers.reports} == {
        "MAP-OWN-001",
        "MAP-PUBLIC-001",
    }
    own_report = next(
        report for report in layers.reports
        if report.report_number == "MAP-OWN-001"
    )
    public_report = next(
        report for report in layers.reports
        if report.report_number == "MAP-PUBLIC-001"
    )
    assert own_report.description == "My private report details"
    assert own_report.ai_confidence_score == 0.81
    assert own_report.can_view_details is True
    assert public_report.status == ReportStatus.VERIFIED
    assert public_report.title is None
    assert public_report.description is None
    assert public_report.ai_confidence_score is None
    assert public_report.can_view_details is False

    assert [incident.title for incident in layers.incidents] == [
        "Verified incident"
    ]
    assert layers.incidents[0].description is None
    assert layers.incidents[0].confidence_score is None
    assert [prediction.hazard_type for prediction in layers.predictions] == [
        HazardType.CYCLONE
    ]
    assert layers.predictions[0].data_source == "STORED_TELEMETRY"
    assert layers.predictions[0].used_fallback_inputs == [
        "pressure_drop_per_hour"
    ]
    assert layers.predictions[0].limitations == ["Prototype estimate only."]
    assert len(layers.weather_observations) == 1
    assert layers.weather_observations[0].source.startswith(
        "Source not recorded"
    )
    assert [alert.title for alert in layers.alerts] == ["Active alert"]
    assert layers.alerts[0].issuer_role == UserRole.AUTHORITY.value
    assert any(point.name == "Mumbai Port" for point in layers.checkpoints)


@pytest.mark.asyncio
async def test_moderator_can_review_unverified_reports_and_events(async_session):
    moderator = await create_user(
        async_session,
        "moderator-map@example.org",
        UserRole.MODERATOR,
    )
    citizen = await create_user(
        async_session,
        "citizen-review-map@example.org",
        UserRole.CITIZEN,
    )
    async_session.add_all([
        HazardReport(
            report_number="MAP-REVIEW-001",
            user_id=citizen.id,
            title="Report requiring review",
            hazard_type=HazardType.HIGH_WAVE,
            severity=SeverityLevel.MEDIUM,
            description="Review details",
            latitude=18.92,
            longitude=72.83,
            status=ReportStatus.PENDING,
        ),
        HazardEvent(
            title="Detected event",
            hazard_type=HazardType.HIGH_WAVE,
            severity=SeverityLevel.MEDIUM,
            latitude=18.92,
            longitude=72.83,
            status="DETECTED",
            description="Reviewer notes",
            confidence_score=0.5,
        ),
    ])
    await async_session.commit()

    layers = await MapService(async_session).get_layers(
        user=moderator,
        min_lat=18.0,
        max_lat=20.0,
        min_lon=72.0,
        max_lon=74.0,
    )

    assert layers.reports[0].description == "Review details"
    assert layers.reports[0].can_view_details is True
    assert layers.incidents[0].status == "DETECTED"
    assert layers.incidents[0].description == "Reviewer notes"
    assert layers.incidents[0].confidence_score == 0.5


@pytest.mark.asyncio
async def test_location_filter_matches_stored_places_and_checkpoints(async_session):
    citizen = await create_user(
        async_session,
        "citizen-location-map@example.org",
        UserRole.CITIZEN,
    )
    async_session.add(WeatherData(
        latitude=18.92,
        longitude=72.83,
        location_name="Mumbai",
        wind_speed=21.0,
    ))
    await async_session.commit()

    layers = await MapService(async_session).get_layers(
        user=citizen,
        min_lat=18.0,
        max_lat=20.0,
        min_lon=72.0,
        max_lon=74.0,
        location_name="mumbai",
    )

    assert [item.location_name for item in layers.weather_observations] == [
        "Mumbai"
    ]
    assert [point.name for point in layers.checkpoints] == ["Mumbai Port"]


@pytest.mark.asyncio
async def test_map_rejects_invalid_viewport_and_date_range(async_session):
    citizen = await create_user(
        async_session,
        "citizen-invalid-map@example.org",
        UserRole.CITIZEN,
    )
    service = MapService(async_session)

    with pytest.raises(ValueError, match="Minimum map bounds"):
        await service.get_layers(
            user=citizen,
            min_lat=20.0,
            max_lat=18.0,
            min_lon=72.0,
            max_lon=74.0,
        )

    with pytest.raises(ValueError, match="start_date must not be after end_date"):
        await service.get_layers(
            user=citizen,
            min_lat=18.0,
            max_lat=20.0,
            min_lon=72.0,
            max_lon=74.0,
            start_date=utc_now(),
            end_date=utc_now() - timedelta(days=1),
        )


@pytest.mark.asyncio
async def test_map_layers_endpoint_requires_authentication(client):
    response = await client.get(
        "/api/v1/map/layers",
        params={
            "min_lat": 18,
            "max_lat": 20,
            "min_lon": 72,
            "max_lon": 74,
        },
    )

    assert response.status_code == 401


@pytest.mark.asyncio
async def test_map_layers_endpoint_returns_viewport_data_for_authenticated_user(
    client,
    async_session,
    monkeypatch,
):
    citizen = await create_user(
        async_session,
        "citizen-map-api@example.org",
        UserRole.CITIZEN,
    )

    async def current_user_override():
        return citizen

    monkeypatch.setitem(
        app.dependency_overrides,
        get_current_user,
        current_user_override,
    )
    response = await client.get(
        "/api/v1/map/layers",
        params={
            "min_lat": 18,
            "max_lat": 20,
            "min_lon": 72,
            "max_lon": 74,
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["reports"] == []
    assert data["incidents"] == []
    assert data["predictions"] == []
    assert data["weather_observations"] == []
    assert data["alerts"] == []
    assert [point["name"] for point in data["checkpoints"]] == ["Mumbai Port"]
