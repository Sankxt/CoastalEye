from datetime import timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from atproto.exceptions import (
    BadRequestError,
    InvokeTimeoutError,
    RateLimitExceededError,
)
from fastapi import HTTPException
from pydantic import ValidationError
from sqlalchemy import select

from app.api.v1.social_media import (
    BlueskyCollector,
    ingest_social_post,
    search_bluesky_posts,
)
from app.collectors.bluesky_collector import (
    BlueskyPostNotFound,
    BlueskyResponseError,
    bluesky_post_url,
)
from app.models.event_source import EventSource
from app.models.hazard_event import HazardEvent
from app.models.role import HazardType, SeverityLevel
from app.models.social_media import SocialMediaPost
from app.repositories.social_repository import SocialRepository
from app.services.correlation_service import CorrelationService
from app.services.social_media_service import SocialMediaService
from app.schemas.social_media import SocialMediaIngest
from app.utils.time import utc_now_naive


@pytest.mark.asyncio
async def test_expired_post_content_and_legacy_copies_are_purged(
    async_session,
):
    now = utc_now_naive()
    raw_content = "Flooding reported near Mumbai."
    expired_post = SocialMediaPost(
        platform="Bluesky",
        post_id="at://did:plc:example/app.bsky.feed.post/expired",
        author="coastal_reporter.bsky.social",
        content=raw_content,
        detected_hazard=HazardType.COASTAL_FLOOD,
        latitude=19.076,
        longitude=72.8777,
        severity=SeverityLevel.HIGH,
        retention_expires_at=now - timedelta(seconds=1),
    )
    retained_post = SocialMediaPost(
        platform="Bluesky",
        post_id="at://did:plc:example/app.bsky.feed.post/current",
        author="coastal_observer.bsky.social",
        content="Current coastal conditions reported.",
        retention_expires_at=now + timedelta(days=1),
    )
    async_session.add_all([expired_post, retained_post])
    await async_session.flush()

    event = HazardEvent(
        hazard_type=HazardType.COASTAL_FLOOD,
        severity=SeverityLevel.HIGH,
        latitude=19.076,
        longitude=72.8777,
        confidence_score=0.5,
        source_count=1,
        title="Coastal flood detected",
        description=raw_content,
        status="DETECTED",
    )
    async_session.add(event)
    await async_session.flush()
    source = EventSource(
        event_id=event.id,
        source_type="SOCIAL_MEDIA",
        source_id=expired_post.id,
        confidence_score=0.5,
        evidence_note=f"Social post #{expired_post.id}: {raw_content}",
    )
    async_session.add(source)
    await async_session.commit()

    purged_count = await SocialMediaService(
        async_session
    ).purge_expired_content()

    await async_session.refresh(expired_post)
    await async_session.refresh(retained_post)
    await async_session.refresh(event)
    await async_session.refresh(source)

    assert purged_count == 1
    assert expired_post.content is None
    assert expired_post.author is None
    assert expired_post.content_purged_at is not None
    assert raw_content not in event.description
    assert raw_content not in source.evidence_note
    assert "[social post text expired]" in event.description
    assert "[social post text expired]" in source.evidence_note
    assert event.status == "DETECTED"
    assert retained_post.content is not None
    assert retained_post.author is not None
    assert await SocialMediaService(
        async_session
    ).purge_expired_content() == 0


def test_bluesky_post_url_requires_at_protocol_uri():
    assert bluesky_post_url(
        "at://did:plc:example/app.bsky.feed.post/abc123"
    ) == "https://bsky.app/profile/did:plc:example/post/abc123"
    assert bluesky_post_url("https://example.com/post/abc123") is None


def test_ingestion_rejects_unsupported_and_invalid_post_ids():
    with pytest.raises(ValidationError):
        SocialMediaIngest(
            platform="Twitter/X",
            post_id="tweet-123",
            content="Flooding near Mumbai.",
        )

    with pytest.raises(ValidationError):
        SocialMediaIngest(
            post_id="at://did:plc:example/app.bsky.feed.like/not-a-post",
            content="Flooding near Mumbai.",
        )


@pytest.mark.asyncio
async def test_collector_rejects_malformed_and_unavailable_posts():
    collector = BlueskyCollector()
    uri = "at://did:plc:example/app.bsky.feed.post/valid"
    post_view = SimpleNamespace(
        uri=uri,
        cid="bafyrecord",
        record=SimpleNamespace(
            text="Flooding reported.",
            created_at="2026-12-11T10:00:00Z",
        ),
        author=SimpleNamespace(handle="observer.bsky.social"),
    )

    try:
        normalized = collector._normalize_post(post_view)
        assert normalized["post_id"] == uri
        assert normalized["author"] == "observer.bsky.social"

        with pytest.raises(BlueskyResponseError):
            collector._normalize_post(
                SimpleNamespace(uri=uri, record=None, author=None)
            )

        collector.login = AsyncMock()
        lookup = AsyncMock(
            side_effect=[
                SimpleNamespace(posts=[post_view]),
                SimpleNamespace(posts=[]),
            ]
        )
        collector.client = SimpleNamespace(
            app=SimpleNamespace(
                bsky=SimpleNamespace(
                    feed=SimpleNamespace(
                        get_posts=lookup
                    )
                )
            )
        )
        collector.close = AsyncMock()

        looked_up = await collector.get_post(uri)
        assert looked_up["content"] == "Flooding reported."
        with pytest.raises(BlueskyPostNotFound):
            await collector.get_post(uri)
    finally:
        await collector.close()


@pytest.mark.asyncio
async def test_duplicate_social_post_insert_returns_existing_row(async_session):
    repository = SocialRepository(async_session)
    uri = "at://did:plc:example/app.bsky.feed.post/duplicate"
    first = await repository.save_post(
        SocialMediaPost(
            platform="Bluesky",
            post_id=uri,
            content="First stored version.",
        )
    )
    duplicate = await repository.save_post(
        SocialMediaPost(
            platform="Bluesky",
            post_id=uri,
            content="Second version should not replace the first.",
        )
    )

    assert duplicate.id == first.id
    assert duplicate.content == "First stored version."


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("provider_error", "expected_status"),
    [
        (BlueskyPostNotFound("unavailable"), 404),
        (BadRequestError(), 422),
        (InvokeTimeoutError(), 504),
        (BlueskyResponseError("malformed"), 502),
    ],
)
async def test_ingest_surfaces_bluesky_availability_errors(
    async_session,
    monkeypatch,
    provider_error,
    expected_status,
):
    async def failed_lookup(self, post_uri):
        raise provider_error

    monkeypatch.setattr(BlueskyCollector, "get_post", failed_lookup)

    with pytest.raises(HTTPException) as raised:
        await ingest_social_post(
            post_in=SocialMediaIngest(
                post_id="at://did:plc:example/app.bsky.feed.post/lookup",
                content="Flooding reported.",
            ),
            session=async_session,
        )

    assert raised.value.status_code == expected_status


@pytest.mark.asyncio
async def test_social_post_creates_unverified_candidate_without_copying_text(
    async_session,
):
    raw_content = "Flooding reported near Mumbai coastline."
    post = await SocialRepository(async_session).save_post(
        SocialMediaPost(
            platform="Bluesky",
            post_id="at://did:plc:example/app.bsky.feed.post/candidate",
            content=raw_content,
            detected_hazard=HazardType.COASTAL_FLOOD,
            extracted_location="Mumbai",
            latitude=19.076,
            longitude=72.8777,
            relevance_score=0.7,
            severity=SeverityLevel.HIGH,
        )
    )

    event = await CorrelationService(
        async_session
    ).correlate_social_post(post)
    source_result = await async_session.execute(
        select(EventSource).where(
            EventSource.source_type == "SOCIAL_MEDIA",
            EventSource.source_id == post.id,
        )
    )
    source = source_result.scalar_one()

    assert event.status == "DETECTED"
    assert event.title == "Potential Coastal Flood social signal"
    assert raw_content not in event.description
    assert raw_content not in source.evidence_note
    assert source.confidence_score == 0.7


@pytest.mark.asyncio
async def test_bluesky_rate_limit_is_returned_as_http_429(
    async_session,
    monkeypatch,
):
    async def rate_limited_search(self, query, limit):
        raise RateLimitExceededError()

    monkeypatch.setattr(
        BlueskyCollector,
        "search_posts",
        rate_limited_search,
    )

    with pytest.raises(HTTPException) as raised:
        await search_bluesky_posts(
            q="cyclone",
            limit=10,
            session=async_session,
        )

    assert raised.value.status_code == 429
