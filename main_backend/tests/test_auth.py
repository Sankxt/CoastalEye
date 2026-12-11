import pytest
from httpx import AsyncClient
from datetime import timedelta
from jose import jwt

from app.core.config import get_settings
from app.core.security import get_password_hash
from app.models.role import UserRole
from app.models.user import User

@pytest.mark.asyncio
async def test_auth_flow(client: AsyncClient):
    # 1. Signup
    signup_payload = {
        "email": "testuser@coastaleye.org",
        "password": "Password123!",
        "full_name": "Test User",
        "role": "CITIZEN"
    }
    signup_res = await client.post("/api/v1/auth/signup", json=signup_payload)
    assert signup_res.status_code == 201
    tokens = signup_res.json()
    assert "access_token" in tokens
    assert "refresh_token" in tokens
    assert tokens["email"] == "testuser@coastaleye.org"

    numeric_domain_login = await client.post("/api/v1/auth/login", json={
        "email": "testuser@123.com",
        "password": "Password123!",
    })
    assert numeric_domain_login.status_code == 422

    # 2. Login
    login_payload = {
        "email": "testuser@coastaleye.org",
        "password": "Password123!"
    }
    login_res = await client.post("/api/v1/auth/login", json=login_payload)
    assert login_res.status_code == 200
    login_tokens = login_res.json()
    assert "access_token" in login_tokens

    # 3. Profile /me
    headers = {"Authorization": f"Bearer {login_tokens['access_token']}"}
    me_res = await client.get("/api/v1/users/me", headers=headers)
    assert me_res.status_code == 200
    profile = me_res.json()
    assert profile["email"] == "testuser@coastaleye.org"
    assert profile["role"] == "CITIZEN"


@pytest.mark.asyncio
async def test_register_endpoint_and_public_role_restriction(client: AsyncClient):
    payload = {
        "email": "citizen@coastaleye.org",
        "password": "Citizen123!",
        "confirm_password": "Citizen123!",
        "full_name": "Citizen One",
    }
    response = await client.post("/api/v1/auth/register", json=payload)
    assert response.status_code == 201
    body = response.json()
    assert body["role"] == "CITIZEN"
    assert "hashed_password" not in body

    mismatch = dict(payload, email="mismatch@coastaleye.org", confirm_password="Wrong123!")
    mismatch_response = await client.post("/api/v1/auth/register", json=mismatch)
    assert mismatch_response.status_code == 422

    moderator = dict(payload, email="moderator@coastaleye.org", role="MODERATOR")
    moderator_response = await client.post("/api/v1/auth/register", json=moderator)
    assert moderator_response.status_code == 422

    numeric_domain = dict(payload, email="numeric@123.com")
    numeric_domain_response = await client.post(
        "/api/v1/auth/register",
        json=numeric_domain,
    )
    assert numeric_domain_response.status_code == 422

    domain_with_numbers = dict(payload, email="mixed@coastal123.com")
    numeric_domain_response = await client.post(
        "/api/v1/auth/register",
        json=domain_with_numbers,
    )
    assert numeric_domain_response.status_code == 422

    alphabetic_domain = dict(payload, email="letters@coastaleye.com")
    alphabetic_domain_response = await client.post(
        "/api/v1/auth/register",
        json=alphabetic_domain,
    )
    assert alphabetic_domain_response.status_code == 201

    numbered_email_name = dict(payload, email="person22@gmaill.com")
    numbered_email_name_response = await client.post(
        "/api/v1/auth/register",
        json=numbered_email_name,
    )
    assert numbered_email_name_response.status_code == 201

    duplicate = await client.post("/api/v1/auth/register", json=payload)
    assert duplicate.status_code == 409


@pytest.mark.asyncio
async def test_inactive_and_stale_role_accounts(client: AsyncClient, async_session):
    inactive = User(
        email="inactive@coastaleye.org",
        hashed_password=get_password_hash("Password123!"),
        full_name="Inactive User",
        role=UserRole.CITIZEN,
        is_active=False,
    )
    async_session.add(inactive)
    await async_session.commit()
    await async_session.refresh(inactive)

    login = await client.post("/api/v1/auth/login", json={
        "email": "inactive@coastaleye.org",
        "password": "Password123!",
    })
    assert login.status_code == 401

    moderator = User(
        email="stale@coastaleye.org",
        hashed_password=get_password_hash("Password123!"),
        full_name="Role Changed User",
        role=UserRole.MODERATOR,
        is_active=True,
    )
    async_session.add(moderator)
    await async_session.commit()
    await async_session.refresh(moderator)

    login = await client.post("/api/v1/auth/login", json={
        "email": "stale@coastaleye.org",
        "password": "Password123!",
    })
    token = login.json()["access_token"]

    moderator.role = UserRole.CITIZEN
    async_session.add(moderator)
    await async_session.commit()

    protected = await client.get(
        "/api/v1/hazard-events/1",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert protected.status_code == 403


@pytest.mark.asyncio
async def test_jwt_expiry_and_malformed_tokens(client: AsyncClient):
    settings = get_settings()
    expired = jwt.encode(
        {
            "sub": "999",
            "role": "CITIZEN",
            "type": "access",
            "exp": 1,
        },
        settings.SECRET_KEY,
        algorithm=settings.ALGORITHM,
    )
    response = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": f"Bearer {expired}"},
    )
    assert response.status_code == 401

    malformed = await client.get(
        "/api/v1/users/me",
        headers={"Authorization": "Bearer not-a-jwt"},
    )
    assert malformed.status_code == 401

    missing = await client.get("/api/v1/users/me")
    assert missing.status_code == 401


@pytest.mark.asyncio
async def test_role_assignment_requires_super_admin_for_admin_roles(
    client: AsyncClient,
    async_session,
):
    admin = User(
        email="role-admin@coastaleye.org",
        hashed_password=get_password_hash("Password123!"),
        role=UserRole.ADMIN,
    )
    super_admin = User(
        email="role-super-admin@coastaleye.org",
        hashed_password=get_password_hash("Password123!"),
        role=UserRole.SUPER_ADMIN,
    )
    target = User(
        email="role-target@coastaleye.org",
        hashed_password=get_password_hash("Password123!"),
        role=UserRole.CITIZEN,
    )
    protected_admin = User(
        email="protected-admin@coastaleye.org",
        hashed_password=get_password_hash("Password123!"),
        role=UserRole.ADMIN,
    )
    async_session.add_all([admin, super_admin, target, protected_admin])
    await async_session.commit()
    await async_session.refresh(admin)
    await async_session.refresh(super_admin)
    await async_session.refresh(target)
    await async_session.refresh(protected_admin)

    admin_login = await client.post("/api/v1/auth/login", json={
        "email": admin.email,
        "password": "Password123!",
    })
    super_admin_login = await client.post("/api/v1/auth/login", json={
        "email": super_admin.email,
        "password": "Password123!",
    })
    admin_headers = {
        "Authorization": f"Bearer {admin_login.json()['access_token']}"
    }
    super_admin_headers = {
        "Authorization": f"Bearer {super_admin_login.json()['access_token']}"
    }

    denied_elevation = await client.put(
        f"/api/v1/users/{target.id}/role",
        json={"role": "ADMIN"},
        headers=admin_headers,
    )
    assert denied_elevation.status_code == 403

    allowed_operational_role = await client.put(
        f"/api/v1/users/{target.id}/role",
        json={"role": "MODERATOR"},
        headers=admin_headers,
    )
    assert allowed_operational_role.status_code == 200
    assert allowed_operational_role.json()["role"] == "MODERATOR"

    denied_admin_demotion = await client.put(
        f"/api/v1/users/{protected_admin.id}/role",
        json={"role": "CITIZEN"},
        headers=admin_headers,
    )
    assert denied_admin_demotion.status_code == 403

    denied_self_change = await client.put(
        f"/api/v1/users/{admin.id}/role",
        json={"role": "MODERATOR"},
        headers=admin_headers,
    )
    assert denied_self_change.status_code == 403

    denied_legacy_assignment = await client.put(
        f"/api/v1/users/{target.id}/role",
        json={"role": "VOLUNTEER"},
        headers=super_admin_headers,
    )
    assert denied_legacy_assignment.status_code == 422

    super_admin_assignment = await client.put(
        f"/api/v1/users/{target.id}/role",
        json={"role": "ADMIN"},
        headers=super_admin_headers,
    )
    assert super_admin_assignment.status_code == 200
    assert super_admin_assignment.json()["role"] == "ADMIN"
