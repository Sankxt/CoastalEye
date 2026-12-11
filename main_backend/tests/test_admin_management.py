import pytest
from httpx import AsyncClient

from app.core.security import get_password_hash
from app.models.alert import Alert
from app.models.role import HazardType, SeverityLevel, UserRole
from app.models.user import User


async def create_account(
    async_session,
    email: str,
    role: UserRole,
) -> User:
    user = User(
        email=email,
        hashed_password=get_password_hash("Password123!"),
        role=role,
    )
    async_session.add(user)
    await async_session.commit()
    await async_session.refresh(user)
    return user


async def login(client: AsyncClient, email: str) -> dict[str, str]:
    response = await client.post("/api/v1/auth/login", json={
        "email": email,
        "password": "Password123!",
    })
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.mark.asyncio
async def test_super_admin_can_manage_status_and_view_audit_and_safe_config(
    client: AsyncClient,
    async_session,
):
    super_admin = await create_account(
        async_session,
        "dashboard-super-admin@coastaleye.org",
        UserRole.SUPER_ADMIN,
    )
    citizen = await create_account(
        async_session,
        "dashboard-citizen@coastaleye.org",
        UserRole.CITIZEN,
    )
    super_admin_headers = await login(client, super_admin.email)

    configuration = await client.get(
        "/api/v1/admin/configuration",
        headers=super_admin_headers,
    )
    assert configuration.status_code == 200
    config_body = configuration.json()
    assert config_body["project_name"]
    assert config_body["access_token_expire_minutes"] > 0
    assert config_body["coastal_alert_radius_km"] > 0
    assert "SECRET_KEY" not in config_body
    assert "DATABASE_URL" not in config_body

    assigned_role = await client.put(
        f"/api/v1/users/{citizen.id}/role",
        json={"role": "MODERATOR"},
        headers=super_admin_headers,
    )
    assert assigned_role.status_code == 200

    deactivated = await client.patch(
        f"/api/v1/users/{citizen.id}/status",
        json={"is_active": False},
        headers=super_admin_headers,
    )
    assert deactivated.status_code == 200
    assert deactivated.json()["is_active"] is False

    self_deactivation = await client.patch(
        f"/api/v1/users/{super_admin.id}/status",
        json={"is_active": False},
        headers=super_admin_headers,
    )
    assert self_deactivation.status_code == 403

    audit_response = await client.get(
        "/api/v1/admin/audit-logs?skip=0&limit=100",
        headers=super_admin_headers,
    )
    assert audit_response.status_code == 200
    user_logs = [
        row
        for row in audit_response.json()
        if row["entity_id"] == str(citizen.id)
    ]
    assert any(row["action"] == "UPDATE_USER_ROLE" for row in user_logs)
    assert any(row["action"] == "UPDATE_USER_STATUS" for row in user_logs)


@pytest.mark.asyncio
async def test_admin_cannot_access_super_admin_management_endpoints(
    client: AsyncClient,
    async_session,
):
    admin = await create_account(
        async_session,
        "dashboard-admin@coastaleye.org",
        UserRole.ADMIN,
    )
    target = await create_account(
        async_session,
        "dashboard-target@coastaleye.org",
        UserRole.CITIZEN,
    )
    active_alert = Alert(
        title="Operational coastal alert",
        description="Active test alert for operational review.",
        hazard_type=HazardType.COASTAL_FLOOD,
        severity=SeverityLevel.HIGH,
        center_latitude=18.9,
        center_longitude=72.8,
        radius_km=25,
    )
    async_session.add(active_alert)
    await async_session.commit()
    await async_session.refresh(active_alert)
    admin_headers = await login(client, admin.email)

    alert_response = await client.get(
        "/api/v1/alerts/management",
        headers=admin_headers,
    )
    assert alert_response.status_code == 200
    assert alert_response.json()[0]["id"] == active_alert.id

    audit_response = await client.get(
        "/api/v1/admin/audit-logs",
        headers=admin_headers,
    )
    assert audit_response.status_code == 403

    configuration = await client.get(
        "/api/v1/admin/configuration",
        headers=admin_headers,
    )
    assert configuration.status_code == 403

    status_update = await client.patch(
        f"/api/v1/users/{target.id}/status",
        json={"is_active": False},
        headers=admin_headers,
    )
    assert status_update.status_code == 403

    citizen = await create_account(
        async_session,
        "dashboard-non-admin@coastaleye.org",
        UserRole.CITIZEN,
    )
    citizen_headers = await login(client, citizen.email)
    forbidden_alert_list = await client.get(
        "/api/v1/alerts/management",
        headers=citizen_headers,
    )
    assert forbidden_alert_list.status_code == 403
