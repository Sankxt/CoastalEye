from datetime import datetime, timezone

import pytest
from httpx import AsyncClient
from app.core.security import get_password_hash
from app.collectors.bluesky_collector import BlueskyCollector
from app.models.role import UserRole
from app.models.user import User

@pytest.mark.asyncio
async def test_news_and_social_ingest(
    client: AsyncClient,
    async_session,
    monkeypatch,
):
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
        "platform": "Bluesky",
        "post_id": "at://did:plc:coastaleye/app.bsky.feed.post/test-9999",
        "author": "@mumbairains",
        "content": "Extreme high waves and flooding reported near Mumbai coastline!"
    }

    async def get_verified_post(self, post_uri):
        return {
            "platform": "Bluesky",
            "post_id": post_uri,
            "author": social_payload["author"],
            "content": social_payload["content"],
            "post_timestamp": datetime.now(timezone.utc),
        }

    monkeypatch.setattr(
        BlueskyCollector,
        "get_post",
        get_verified_post,
    )

    unauthorized_posts = await client.get(
        "/api/v1/social-media/posts"
    )
    assert unauthorized_posts.status_code == 401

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
    assert social_data["source_url"] == (
        "https://bsky.app/profile/did:plc:coastaleye/post/test-9999"
    )
    assert 0.0 < social_data["relevance_score"] <= 1.0
