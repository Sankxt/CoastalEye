from datetime import datetime, timezone, timedelta
from typing import List, Optional

from fastapi import APIRouter, Depends, Query, status

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session

from app.services.social_media_service import SocialMediaService

from app.schemas.social_media import (
    SocialMediaPostRead,
    SocialMediaIngest,
)

from app.models.role import HazardType, UserRole
from app.api.deps import require_roles

from app.collectors.bluesky_collector import BlueskyCollector


router = APIRouter(
    prefix="/social-media",
    tags=["Social Media Hazard Signals"],
)


# ============================================================
# LIVE SOCIAL MEDIA WINDOW
# ============================================================

# Only Bluesky posts from the last 48 hours are considered
# live/recent hazard signals.
#
# Older posts can still remain in the database for historical
# analysis, but they are not returned by the live Bluesky
# search endpoint.
SOCIAL_POST_MAX_AGE_HOURS = 48


# ============================================================
# HELPER: CHECK WHETHER POST IS RECENT
# ============================================================

def is_recent_post(
    post_timestamp: Optional[datetime],
) -> bool:
    """
    Return True when the post timestamp is within the
    configured 48-hour live window.

    Future timestamps up to 5 minutes are also accepted to
    tolerate small clock differences.
    """

    if post_timestamp is None:
        return False

    # --------------------------------------------------------
    # Normalize post timestamp to naive UTC
    # --------------------------------------------------------

    if post_timestamp.tzinfo is not None:
        post_timestamp = (
            post_timestamp
            .astimezone(timezone.utc)
            .replace(tzinfo=None)
        )

    # --------------------------------------------------------
    # Current UTC time
    # --------------------------------------------------------

    current_time = datetime.now(timezone.utc).replace(
        tzinfo=None
    )

    # --------------------------------------------------------
    # Calculate allowed time window
    # --------------------------------------------------------

    oldest_allowed_time = (
        current_time
        - timedelta(hours=SOCIAL_POST_MAX_AGE_HOURS)
    )

    newest_allowed_time = (
        current_time
        + timedelta(minutes=5)
    )

    # --------------------------------------------------------
    # Check timestamp
    # --------------------------------------------------------

    return (
        oldest_allowed_time
        <= post_timestamp
        <= newest_allowed_time
    )


# ============================================================
# EXISTING: MANUAL SOCIAL MEDIA INGEST
# ============================================================

@router.post(
    "/ingest",
    response_model=SocialMediaPostRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_roles([
        UserRole.MODERATOR,
        UserRole.ADMIN,
        UserRole.SUPER_ADMIN,
    ]))],
)
async def ingest_social_post(
    post_in: SocialMediaIngest,
    session: AsyncSession = Depends(get_session),
):
    """
    Ingest and automatically classify a public social media
    post with NLP.
    """

    service = SocialMediaService(session)

    return await service.ingest_post(post_in)


# ============================================================
# EXISTING: GET STORED SOCIAL MEDIA POSTS
# ============================================================

@router.get(
    "/posts",
    response_model=List[SocialMediaPostRead],
)
async def list_social_posts(
    hazard_type: Optional[HazardType] = None,
    limit: int = Query(50, gt=0, le=200),
    session: AsyncSession = Depends(get_session),
):
    """
    List stored social media signals.
    """

    service = SocialMediaService(session)

    return await service.get_posts(
        hazard_type=hazard_type,
        limit=limit,
    )


# ============================================================
# BLUESKY SEARCH + COASTALEYE INGESTION
# ============================================================

@router.get(
    "/bluesky/search",
    response_model=List[SocialMediaPostRead],
    dependencies=[Depends(require_roles([
        UserRole.MODERATOR,
        UserRole.ADMIN,
        UserRole.SUPER_ADMIN,
    ]))],
)
async def search_bluesky_posts(
    q: str = Query(
        ...,
        min_length=1,
        description="Bluesky search keyword",
    ),
    limit: int = Query(
        10,
        gt=0,
        le=100,
    ),
    session: AsyncSession = Depends(get_session),
):
    """
    Search public Bluesky posts and process only recent
    posts through CoastalEye's live hazard pipeline.

    Live window:
        Last 48 hours

    Pipeline:

        Bluesky
          ↓
        Collector
          ↓
        48-hour freshness filter
          ↓
        SocialMediaIngest
          ↓
        SocialMediaService
          ↓
        NLP / Location / Severity
          ↓
        CorrelationService
          ↓
        PostgreSQL
    """

    # --------------------------------------------------------
    # Create Bluesky collector
    # --------------------------------------------------------

    collector = BlueskyCollector()

    # --------------------------------------------------------
    # Search Bluesky
    # --------------------------------------------------------

    bluesky_posts = await collector.search_posts(
        query=q,
        limit=limit,
    )

    # --------------------------------------------------------
    # Existing CoastalEye service
    # --------------------------------------------------------

    service = SocialMediaService(session)

    saved_posts = []

    # --------------------------------------------------------
    # Process Bluesky posts
    # --------------------------------------------------------

    for bluesky_post in bluesky_posts:

        post_timestamp = bluesky_post.get(
            "post_timestamp"
        )

        # ----------------------------------------------------
        # 48-HOUR FRESHNESS FILTER
        # ----------------------------------------------------
        #
        # Old posts are ignored by the LIVE search endpoint.
        #
        # Example:
        #
        # September 22 → accepted
        # September 21 → accepted
        # September 20 → accepted
        # September 19 → rejected
        # July 30       → rejected
        # October 2025  → rejected
        #
        # They are NOT sent to SocialMediaService and therefore
        # are not returned from this live endpoint.
        # ----------------------------------------------------

        if not is_recent_post(post_timestamp):
            continue

        # ----------------------------------------------------
        # Convert Bluesky post to existing CoastalEye schema
        # ----------------------------------------------------

        post_in = SocialMediaIngest(
            platform=bluesky_post["platform"],
            post_id=bluesky_post["post_id"],
            author=bluesky_post["author"],
            content=bluesky_post["content"],
            post_timestamp=post_timestamp,
        )

        # ----------------------------------------------------
        # Send through existing pipeline
        # ----------------------------------------------------

        saved_post = await service.ingest_post(
            post_in
        )

        saved_posts.append(saved_post)

    # --------------------------------------------------------
    # Return ONLY recent database records
    # --------------------------------------------------------

    return saved_posts