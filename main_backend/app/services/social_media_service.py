
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.collectors.bluesky_collector import bluesky_post_url
from app.core.config import get_settings
from app.models.event_source import EventSource
from app.models.hazard_event import HazardEvent
from app.repositories.social_repository import SocialRepository
from app.models.social_media import SocialMediaPost
from app.models.role import HazardType
from app.schemas.social_media import SocialMediaIngest

from app.ai.nlp_news_social.ner_location_extractor import (
    extract_coastal_location,
)
from app.ai.nlp_news_social.hazard_classifier import (
    classify_hazard_text,
    score_hazard_relevance,
)
from app.ai.nlp_news_social.urgency_scorer import (
    score_urgency_and_severity,
)

from app.utils.time import utc_now
from app.services.correlation_service import CorrelationService


# ============================================================
# CONFIGURATION
# ============================================================

SOCIAL_POST_MAX_AGE_HOURS = 48
MAX_FUTURE_SKEW_MINUTES = 5


class SocialMediaService:
    """Ingest, classify, store, and correlate social media posts."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.social_repo = SocialRepository(session)
        self._retention_cleanup_checked = False

    async def _ensure_retention_cleanup(self) -> None:
        if not self._retention_cleanup_checked:
            await self.purge_expired_content()
            self._retention_cleanup_checked = True

    async def get_existing_post(
        self,
        platform: str,
        post_id: str,
    ) -> Optional[SocialMediaPost]:
        await self._ensure_retention_cleanup()
        return await self.social_repo.get_post_by_platform_and_id(
            platform=platform,
            post_id=post_id,
        )

    # ========================================================
    # TIMESTAMP HELPERS
    # ========================================================

    @staticmethod
    def _as_naive_utc(value: datetime) -> datetime:
        """
        Normalize a datetime to naive UTC.

        Naive timestamps are treated as UTC because the database
        stores post_timestamp without timezone information.
        """
        if value.tzinfo is not None:
            return value.astimezone(timezone.utc).replace(
                tzinfo=None
            )

        return value

    @classmethod
    def _is_recent(
        cls,
        timestamp: datetime,
        now: datetime,
    ) -> bool:
        """Check whether a post falls within the accepted time window."""
        timestamp = cls._as_naive_utc(timestamp)
        now = cls._as_naive_utc(now)

        oldest_allowed = now - timedelta(
            hours=SOCIAL_POST_MAX_AGE_HOURS
        )
        newest_allowed = now + timedelta(
            minutes=MAX_FUTURE_SKEW_MINUTES
        )

        return oldest_allowed <= timestamp <= newest_allowed

    # ========================================================
    # INGEST SOCIAL MEDIA POST
    # ========================================================

    async def ingest_post(
        self,
        post_in: SocialMediaIngest,
    ) -> SocialMediaPost:
        """
        Process a social media post.

        Pipeline:
            1. Retention cleanup
            2. Duplicate check
            3. Timestamp normalization
            4. Hazard and relevance classification
            5. Location extraction
            6. Urgency and severity scoring
            7. Database persistence
            8. Recent-post hazard correlation
        """

        # 1. Check for an existing post.
        existing_post = await self.get_existing_post(
            platform=post_in.platform,
            post_id=post_in.post_id,
        )

        if existing_post is not None:
            return existing_post

        # 2. Normalize the post timestamp.
        post_timestamp = (
            post_in.post_timestamp
            if post_in.post_timestamp is not None
            else utc_now()
        )

        if post_timestamp.tzinfo is None or post_timestamp.utcoffset() is None:
            post_timestamp = post_timestamp.replace(tzinfo=timezone.utc)
        else:
            post_timestamp = post_timestamp.astimezone(timezone.utc)
        current_time = self._as_naive_utc(utc_now())

        recent = self._is_recent(
            post_timestamp,
            current_time,
        )

        # 3. Classify the hazard.
        hazard_type = classify_hazard_text(post_in.content)
        relevance_score = score_hazard_relevance(
            post_in.content,
            hazard_type,
        )

        # 4. Extract location information.
        location_name, latitude, longitude = (
            extract_coastal_location(post_in.content)
        )

        # 5. Calculate urgency and severity.
        urgency, severity, _ = score_urgency_and_severity(
            post_in.content
        )

        # 6. Create the database model.
        post = SocialMediaPost(
            platform=post_in.platform,
            post_id=post_in.post_id,
            author=post_in.author,
            content=post_in.content,
            source_url=bluesky_post_url(post_in.post_id),
            relevance_score=relevance_score,
            detected_hazard=hazard_type,
            extracted_location=location_name,
            latitude=latitude,
            longitude=longitude,
            sentiment_score=-0.4 if urgency > 0.5 else 0.0,
            urgency_score=urgency,
            severity=severity,
            post_timestamp=post_timestamp,
            retention_expires_at=(
                current_time
                + timedelta(
                    days=get_settings().SOCIAL_MEDIA_RETENTION_DAYS
                )
            ),
        )

        # 7. Persist the post, including historical posts.
        saved_post = await self.social_repo.save_post(post)

        # Historical posts remain available for analytics,
        # but should not create or update active hazard events.
        if not recent:
            return saved_post

        # 8. Validate the data required for correlation.
        if (
            saved_post.detected_hazard is None
            or saved_post.latitude is None
            or saved_post.longitude is None
        ):
            return saved_post

        if not (
            -90 <= saved_post.latitude <= 90
            and -180 <= saved_post.longitude <= 180
        ):
            return saved_post

        # 9. Correlate the post with existing hazard events.
        correlation_service = CorrelationService(self.session)

        await correlation_service.correlate_social_post(
            saved_post
        )

        return saved_post

    # ========================================================
    # GET SOCIAL MEDIA POSTS
    # ========================================================

    async def get_posts(
        self,
        hazard_type: Optional[HazardType] = None,
        limit: int = 50,
    ) -> List[SocialMediaPost]:
        """Return stored posts, optionally filtered by hazard type."""

        await self._ensure_retention_cleanup()
        safe_limit = max(1, min(limit, 100))

        return await self.social_repo.get_recent_posts(
            hazard_type=hazard_type,
            limit=safe_limit,
        )

    async def purge_expired_content(self) -> int:
        """Purge expired post text and author data, including legacy copies."""
        now = self._as_naive_utc(utc_now())
        expired_posts = await self.social_repo.get_expired_posts(now)
        if not expired_posts:
            return 0

        content_by_id = {
            post.id: post.content
            for post in expired_posts
            if post.id is not None and post.content
        }
        source_ids = [
            post.id for post in expired_posts if post.id is not None
        ]
        sources = []
        events_by_id = {}

        if source_ids:
            source_result = await self.session.execute(
                select(EventSource).where(
                    EventSource.source_type == "SOCIAL_MEDIA",
                    EventSource.source_id.in_(source_ids),
                )
            )
            sources = list(source_result.scalars().all())
            event_ids = {
                source.event_id for source in sources
            }
            if event_ids:
                event_result = await self.session.execute(
                    select(HazardEvent).where(
                        HazardEvent.id.in_(event_ids)
                    )
                )
                events_by_id = {
                    event.id: event
                    for event in event_result.scalars().all()
                }

        legacy_event_copies: dict[int, set[str]] = {}
        for source in sources:
            content = content_by_id.get(source.source_id)
            if content:
                if source.evidence_note and content in source.evidence_note:
                    legacy_event_copies.setdefault(
                        source.event_id, set()
                    ).add(content)
                    source.evidence_note = source.evidence_note.replace(
                        content,
                        "[social post text expired]",
                    )

        for event_id, expired_content in legacy_event_copies.items():
            event = events_by_id.get(event_id)
            if event is not None and event.description in expired_content:
                event.description = "[social post text expired]"

        for post in expired_posts:
            post.content = None
            post.author = None
            post.content_purged_at = now

        await self.session.commit()
        return len(expired_posts)
