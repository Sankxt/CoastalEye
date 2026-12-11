import pytest
from httpx import AsyncClient
from app.core.security import get_password_hash
from app.models.role import UserRole
from app.models.user import User

@pytest.mark.asyncio
async def test_uuid_and_coin_rewards_flow(client: AsyncClient, async_session):
    # 1. Register a Citizen user
    citizen_payload = {
        "email": "coastal_hero@coastaleye.org",
        "password": "Password123!",
        "full_name": "Coastal Hero",
        "role": "CITIZEN"
    }
    res = await client.post("/api/v1/auth/signup", json=citizen_payload)
    assert res.status_code == 201
    citizen_token = res.json()["access_token"]
    citizen_headers = {"Authorization": f"Bearer {citizen_token}"}

    # 2. Provision the trusted Authority user directly in the test database
    authority = User(
        email="lead_officer@coastaleye.org",
        hashed_password=get_password_hash("Password123!"),
        full_name="Disaster Officer",
        role=UserRole.AUTHORITY,
    )
    async_session.add(authority)
    await async_session.commit()
    await async_session.refresh(authority)

    authority_login = await client.post("/api/v1/auth/login", json={
        "email": "lead_officer@coastaleye.org",
        "password": "Password123!",
    })
    assert authority_login.status_code == 200
    authority_token = authority_login.json()["access_token"]
    authority_headers = {"Authorization": f"Bearer {authority_token}"}

    # 3. Check Citizen profile - verify UUID and initial 0 coins
    me_res = await client.get("/api/v1/users/me", headers=citizen_headers)
    assert me_res.status_code == 200
    user_data = me_res.json()
    assert "uuid" in user_data
    assert len(user_data["uuid"]) > 20
    assert user_data["coins"] == 0

    # 4. Submit a hazard report
    report_payload = {
        "title": "Severe high waves at Mumbai Port",
        "hazard_type": "HIGH_WAVE",
        "severity": "HIGH",
        "description": "Severe 4-meter waves overtopping sea wall at port harbor.",
        "latitude": 18.9220,
        "longitude": 72.8347,
        "location_name": "Mumbai Port"
    }
    report_res = await client.post("/api/v1/reports/", json=report_payload, headers=citizen_headers)
    assert report_res.status_code == 201
    report_data = report_res.json()
    report_id = report_data["id"]

    # 5. Authority verifies the report as TRUE
    verify_payload = {
        "status": "VERIFIED",
        "moderator_notes": "Confirmed by coastal CCTV and satellite telemetry."
    }
    v_res = await client.put(f"/api/v1/reports/{report_id}/verify", json=verify_payload, headers=authority_headers)
    assert v_res.status_code == 200
    v_data = v_res.json()
    assert v_data["status"] == "VERIFIED"
    assert v_data["coins_rewarded"] >= 50

    # 6. Verify reporter's coin balance increased
    updated_me = await client.get("/api/v1/users/me", headers=citizen_headers)
    assert updated_me.status_code == 200
    assert updated_me.json()["coins"] >= 50

    # 7. Verify UUID lookup endpoint
    uuid_res = await client.get(f"/api/v1/users/by-uuid/{user_data['uuid']}")
    assert uuid_res.status_code == 200
    assert uuid_res.json()["email"] == "coastal_hero@coastaleye.org"
    assert uuid_res.json()["coins"] >= 50

    # 8. Verify leaderboard
    lb_res = await client.get("/api/v1/users/leaderboard")
    assert lb_res.status_code == 200
    leaderboard = lb_res.json()
    assert len(leaderboard) > 0
    assert any(u["uuid"] == user_data["uuid"] for u in leaderboard)
