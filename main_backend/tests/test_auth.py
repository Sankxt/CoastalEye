import pytest
from httpx import AsyncClient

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
