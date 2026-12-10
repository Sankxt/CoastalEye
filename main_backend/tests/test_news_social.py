import pytest
from httpx import AsyncClient
from app.core.security import get_password_hash
from app.models.role import UserRole
from app.models.user import User

@pytest.mark.asyncio
async def test_news_and_social_ingest(client: AsyncClient, async_session):
    # Test News Ingest with NLP
    news_payload = {
        "title": "Severe Cyclone Warning Issued for Ratnagiri and Konkan coast",
        "source_publisher": "Coastal Disaster Network",
        "article_url": "https://cdn.example.org/alerts/ratnagiri-storm-2026",
        "content_snippet": "High waves and extreme gale winds approaching Ratnagiri port."
    }
    news_res = await client.post("/api/v1/news/ingest", json=news_payload)
    assert news_res.status_code == 201
    news_data = news_res.json()
    assert news_data["detected_hazard"] == "CYCLONE"
    assert news_data["extracted_location"] == "Ratnagiri"
    assert news_data["latitude"] is not None

    # Test Social Media Post Ingest with NLP
    social_payload = {
        "platform": "Twitter/X",
        "post_id": "tweet_9999",
        "author": "@mumbairains",
        "content": "Extreme high waves and flooding reported near Mumbai coastline!"
    }
    moderator = User(
        email="social-moderator@coastaleye.org",
        hashed_password=get_password_hash("Password123!"),
        full_name="Social Moderator",
        role=UserRole.MODERATOR,
    )
    async_session.add(moderator)
    await async_session.commit()
    login = await client.post("/api/v1/auth/login", json={
        "email": "social-moderator@coastaleye.org",
        "password": "Password123!",
    })
    assert login.status_code == 200
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    social_res = await client.post(
        "/api/v1/social-media/ingest",
        json=social_payload,
        headers=headers,
    )
    assert social_res.status_code == 201
    social_data = social_res.json()
    assert social_data["detected_hazard"] == "HIGH_WAVE"
    assert social_data["extracted_location"] == "Mumbai"
