import math

import pytest
from httpx import AsyncClient
from sqlmodel import select

from app.models.hazard_event import HazardEvent
from app.models.monitoring_location import MonitoringLocation
from app.models.notification import Notification
from app.models.role import HazardType, SeverityLevel, UserRole
from app.models.user import User
from app.repositories.alert_repository import AlertRepository
from app.repositories.hazard_event_repository import HazardEventRepository
from app.repositories.monitoring_location_repository import (
    MonitoringLocationRepository,
)
from app.schemas.alert import AlertCreate
from app.services.alert_service import AlertService
from app.services.hazard_event_service import HazardEventService


EARTH_RADIUS_KM = 6371.0


def longitude_offset_for_distance(distance_km: float) -> float:
    return math.degrees(distance_km / EARTH_RADIUS_KM)


async def create_user(async_session, email: str, role: UserRole) -> User:
    user = User(
        email=email,
        hashed_password="test-hash",
        role=role,
    )
    async_session.add(user)
    await async_session.commit()
    await async_session.refresh(user)
    return user


@pytest.mark.asyncio
async def test_verified_event_radius_boundaries_are_enforced(async_session):
    expected_titles = {
        "Verified event 0",
        "Verified event 1",
        "Verified event 2",
    }
    for index, distance_km in enumerate(
        [5.0, 24.9, 25.0, 25.1, 40.0]
    ):
        async_session.add(
            HazardEvent(
                hazard_type=HazardType.COASTAL_FLOOD,
                severity=SeverityLevel.HIGH,
                latitude=0.0,
                longitude=longitude_offset_for_distance(distance_km),
                confidence_score=0.9,
                source_count=1,
                title=f"Verified event {index}",
                status="VERIFIED",
            )
        )
    async_session.add(
        HazardEvent(
            hazard_type=HazardType.COASTAL_FLOOD,
            severity=SeverityLevel.HIGH,
            latitude=0.0,
            longitude=0.01,
            confidence_score=0.9,
            source_count=1,
            title="Unverified event",
            status="DETECTED",
        )
    )
    await async_session.commit()

    events = await HazardEventRepository(
        async_session
    ).get_verified_events_nearby(0.0, 0.0, 25.0)

    assert {event.title for event in events} == expected_titles


@pytest.mark.asyncio
async def test_nearby_event_service_requires_saved_user_location(async_session):
    user = await create_user(
        async_session,
        "locationless@coastaleye.test",
        UserRole.CITIZEN,
    )

    events = await HazardEventService(
        async_session
    ).list_nearby_verified_events(user.id)

    assert events == []


@pytest.mark.asyncio
async def test_nearby_alert_notifications_are_private_and_capped_at_25_km(
    async_session,
):
    authority = await create_user(
        async_session,
        "authority@coastaleye.test",
        UserRole.AUTHORITY,
    )
    recipients = [
        await create_user(
            async_session,
            f"citizen-{distance}@coastaleye.test",
            UserRole.CITIZEN,
        )
        for distance in [5.0, 24.9, 25.0, 25.1]
    ]
    moderator = await create_user(
        async_session,
        "moderator@coastaleye.test",
        UserRole.MODERATOR,
    )

    location_repository = MonitoringLocationRepository(async_session)
    for user, distance_km in zip(recipients, [5.0, 24.9, 25.0, 25.1]):
        await location_repository.save(
            MonitoringLocation(
                user_id=user.id,
                latitude=0.0,
                longitude=longitude_offset_for_distance(distance_km),
                source="MANUAL",
            )
        )
    await location_repository.save(
        MonitoringLocation(
            user_id=moderator.id,
            latitude=0.0,
            longitude=0.0,
            source="MANUAL",
        )
    )

    alert = await AlertService(async_session).issue_alert(
        authority.id,
        AlertCreate(
            title="Coastal flood warning",
            description="Move away from the shoreline.",
            hazard_type=HazardType.COASTAL_FLOOD,
            center_latitude=0.0,
            center_longitude=0.0,
        ),
    )
    notifications = await async_session.execute(
        select(Notification).where(Notification.alert_id == alert.id)
    )
    notified_user_ids = {
        notification.user_id for notification in notifications.scalars().all()
    }
    assert notified_user_ids == {
        user.id for user in recipients[:3]
    }

    for user in recipients:
        user_notifications = await AlertRepository(
            async_session
        ).get_user_notifications(user.id, limit=50)
        if user.id in {recipients[0].id, recipients[1].id, recipients[2].id}:
            assert any(item.alert_id == alert.id for item in user_notifications)
        else:
            assert user_notifications == []

    assert await AlertRepository(async_session).get_user_notifications(
        moderator.id,
        limit=50,
    ) == []


@pytest.mark.asyncio
async def test_user_cannot_mark_another_users_notification_as_read(async_session):
    owner = await create_user(
        async_session,
        "notification-owner@coastaleye.test",
        UserRole.CITIZEN,
    )
    other_user = await create_user(
        async_session,
        "notification-other@coastaleye.test",
        UserRole.CITIZEN,
    )
    notification = Notification(
        user_id=owner.id,
        title="Private alert",
        message="Nearby event",
    )
    async_session.add(notification)
    await async_session.commit()
    await async_session.refresh(notification)

    result = await AlertRepository(async_session).mark_user_notification_read(
        notification.id,
        other_user.id,
    )

    assert result is None
    await async_session.refresh(notification)
    assert notification.is_read is False


@pytest.mark.asyncio
async def test_saved_location_is_private_and_filters_citizen_event_feed(
    client: AsyncClient,
    async_session,
):
    signup = await client.post(
        "/api/v1/auth/signup",
        json={
            "email": "nearby-user@coastaleye.org",
            "password": "Password123!",
            "full_name": "Nearby User",
            "role": "CITIZEN",
        },
    )
    assert signup.status_code == 201
    token = signup.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    location_response = await client.put(
        "/api/v1/users/me/monitoring-location",
        headers=headers,
        json={
            "latitude": 0.0,
            "longitude": 0.0,
            "source": "MANUAL",
        },
    )
    assert location_response.status_code == 200
    assert location_response.json()["alert_radius_km"] == 25.0

    nearby = HazardEvent(
        hazard_type=HazardType.COASTAL_FLOOD,
        severity=SeverityLevel.HIGH,
        latitude=0.0,
        longitude=longitude_offset_for_distance(5.0),
        confidence_score=0.9,
        source_count=1,
        title="Near verified event",
        status="VERIFIED",
    )
    far = HazardEvent(
        hazard_type=HazardType.COASTAL_FLOOD,
        severity=SeverityLevel.HIGH,
        latitude=0.0,
        longitude=longitude_offset_for_distance(25.1),
        confidence_score=0.9,
        source_count=1,
        title="Far verified event",
        status="VERIFIED",
    )
    unverified = HazardEvent(
        hazard_type=HazardType.COASTAL_FLOOD,
        severity=SeverityLevel.HIGH,
        latitude=0.0,
        longitude=longitude_offset_for_distance(1.0),
        confidence_score=0.9,
        source_count=1,
        title="Nearby unverified event",
        status="DETECTED",
    )
    async_session.add_all([nearby, far, unverified])
    await async_session.commit()

    response = await client.get(
        "/api/v1/hazard-events/nearby",
        headers=headers,
    )
    assert response.status_code == 200
    assert [event["title"] for event in response.json()] == [
        "Near verified event"
    ]

    other_signup = await client.post(
        "/api/v1/auth/signup",
        json={
            "email": "other-nearby-user@coastaleye.org",
            "password": "Password123!",
            "full_name": "Other User",
            "role": "CITIZEN",
        },
    )
    other_headers = {
        "Authorization": f"Bearer {other_signup.json()['access_token']}"
    }
    other_location = await client.get(
        "/api/v1/users/me/monitoring-location",
        headers=other_headers,
    )
    assert other_location.status_code == 200
    assert other_location.json()["latitude"] is None

    invalid_location = await client.put(
        "/api/v1/users/me/monitoring-location",
        headers=headers,
        json={
            "latitude": 91,
            "longitude": 0,
            "source": "MANUAL",
        },
    )
    assert invalid_location.status_code == 422

    moved_location = await client.put(
        "/api/v1/users/me/monitoring-location",
        headers=headers,
        json={
            "latitude": 0.0,
            "longitude": 1.0,
            "source": "MANUAL",
        },
    )
    assert moved_location.status_code == 200
    moved_events = await client.get(
        "/api/v1/hazard-events/nearby",
        headers=headers,
    )
    assert moved_events.status_code == 200
    assert moved_events.json() == []
