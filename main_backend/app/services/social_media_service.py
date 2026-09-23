from datetime import datetime, timezone, timedelta
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.social_repository import SocialRepository
from app.models.social_media import SocialMediaPost
from app.models.role import HazardType

from app.schemas.social_media import SocialMediaIngest

from app.ai.nlp_news_social.ner_location_extractor import (
    extract_coastal_location,
)

from app.ai.nlp_news_social.hazard_classifier import (
    classify_hazard_text,
)

from app.ai.nlp_news_social.urgency_scorer import (
    score_urgency_and_severity,
)

from app.utils.time import utc_now

from app.services.correlation_service import (
    CorrelationService,
)


# ============================================================
# SOCIAL MEDIA FRESHNESS CONFIGURATION
# ============================================================

# Only posts from the most recent 48 hours are allowed
# to create/update active HazardEvents.
#
# Older posts are still stored in social_media_posts so they
# can be used later for historical analytics.
SOCIAL_POST_MAX_AGE_HOURS = 48


class SocialMediaService:

    def __init__(
        self,
        session: AsyncSession,
    ):
        self.session = session

        self.social_repo = SocialRepository(session)

    async def ingest_post(
        self,
        post_in: SocialMediaIngest,
    ) -> SocialMediaPost:

        # ========================================================
        # DUPLICATE CHECK
        # ========================================================

        existing_post = await self.social_repo.get_post_by_platform_and_id(
            platform=post_in.platform,
            post_id=post_in.post_id,
        )

        if existing_post:

            # The post already exists in the database.
            #
            # Do NOT create another SocialMediaPost.
            # Do NOT create another EventSource.
            # Do NOT increase event confidence.

            return existing_post

        # ========================================================
        # NORMALIZE POST TIMESTAMP
        # ========================================================
        #
        # PostgreSQL currently stores post_timestamp as:
        #
        # TIMESTAMP WITHOUT TIME ZONE
        #
        # Bluesky may provide timestamps such as:
        #
        # 2026-09-22T10:30:00Z
        #
        # Convert timezone-aware timestamps to UTC and remove
        # timezone information before storing them.
        # ========================================================

        post_timestamp = (
            post_in.post_timestamp
            or utc_now()
        )

        if post_timestamp.tzinfo is not None:
            post_timestamp = (
                post_timestamp
                .astimezone(timezone.utc)
                .replace(tzinfo=None)
            )

        # ========================================================
        # CURRENT UTC TIME
        # ========================================================

        current_time = utc_now()

        # utc_now() should normally return a naive UTC datetime.
        # Make sure both timestamps use the same format.
        if current_time.tzinfo is not None:
            current_time = (
                current_time
                .astimezone(timezone.utc)
                .replace(tzinfo=None)
            )

        # ========================================================
        # CHECK POST AGE
        # ========================================================

        post_age = current_time - post_timestamp

        max_post_age = timedelta(
            hours=SOCIAL_POST_MAX_AGE_HOURS
        )

        is_recent_post = (
            timedelta(0) <= post_age <= max_post_age
        )

        # ========================================================
        # NLP PROCESSING
        # ========================================================

        hazard_type = classify_hazard_text(
            post_in.content
        )

        loc_name, lat, lon = extract_coastal_location(
            post_in.content
        )

        urgency, severity, _ = score_urgency_and_severity(
            post_in.content
        )

        # ========================================================
        # CREATE SOCIAL MEDIA POST
        # ========================================================

        post = SocialMediaPost(
            platform=post_in.platform,
            post_id=post_in.post_id,
            author=post_in.author,
            content=post_in.content,
            detected_hazard=hazard_type,
            extracted_location=loc_name,
            latitude=lat,
            longitude=lon,
            sentiment_score=(
                -0.4 if urgency > 0.5 else 0.0
            ),
            urgency_score=urgency,
            severity=severity,
            post_timestamp=post_timestamp,
        )

        # ========================================================
        # SAVE POST
        # ========================================================

        saved_post = await self.social_repo.save_post(
            post
        )

        # ========================================================
        # CORRELATE WITH HAZARD EVENT
        # ========================================================
        #
        # IMPORTANT:
        #
        # A social post can be stored even when it is older than
        # 48 hours.
        #
        # However, an old post must NOT create or update an
        # active HazardEvent.
        #
        # This prevents old Bluesky posts such as:
        #
        # October 2025 -> collected in September 2026
        #
        # from becoming current 2026 hazard events.
        # ========================================================

        if not is_recent_post:
            return saved_post

        # ========================================================
        # ONLY RECENT POSTS WITH HAZARD + LOCATION
        # ========================================================

        if (
            saved_post.detected_hazard is not None
            and saved_post.latitude is not None
            and saved_post.longitude is not None
        ):

            correlation_service = CorrelationService(
                self.session
            )

            await correlation_service.correlate_social_post(
                saved_post
            )

        return saved_post

    async def get_posts(
        self,
        hazard_type: Optional[HazardType] = None,
        limit: int = 50,
    ) -> List[SocialMediaPost]:

        return await self.social_repo.get_recent_posts(
            hazard_type=hazard_type,
            limit=limit,
        )