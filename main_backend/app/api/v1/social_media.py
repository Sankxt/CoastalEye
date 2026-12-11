from datetime import datetime, timezone, timedelta
from math import ceil
from typing import List, Optional

from atproto.exceptions import (
    BadRequestError,
    InvokeTimeoutError,
    NetworkError,
    RateLimitExceededError,
    UnauthorizedError,
)
from fastapi import APIRouter, Depends, HTTPException, Query, status

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session

from app.services.social_media_service import SocialMediaService

from app.schemas.social_media import (
    SocialMediaPostRead,
    SocialMediaIngest,
)

from app.models.role import HazardType, UserRole
from app.api.deps import require_roles

from app.collectors.bluesky_collector import (
    BlueskyCollector,
    BlueskyConfigurationError,
    BlueskyPostNotFound,
    BlueskyResponseError,
)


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


def _bluesky_http_error(error: Exception) -> HTTPException:
    if isinstance(error, RateLimitExceededError):
        retry_after = error.retry_after
        if retry_after is None and error.reset_at is not None:
            retry_after = max(
                0.0,
                (error.reset_at - datetime.now(timezone.utc)).total_seconds(),
            )
        headers = {}
        if retry_after is not None:
            headers["Retry-After"] = str(max(1, ceil(retry_after)))
        return HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Bluesky rate limit reached. Retry after the indicated delay.",
            headers=headers,
        )

    if isinstance(error, BlueskyPostNotFound):
        return HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="The Bluesky post is unavailable or has been deleted.",
        )

    if isinstance(error, BadRequestError):
        return HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Bluesky rejected the post identifier.",
        )

    if isinstance(error, InvokeTimeoutError):
        return HTTPException(
            status_code=status.HTTP_504_GATEWAY_TIMEOUT,
            detail="Bluesky did not respond before the request timed out.",
        )

    if isinstance(error, (BlueskyConfigurationError, UnauthorizedError)):
        return HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Bluesky integration is not configured or authorized.",
        )

    if isinstance(error, (NetworkError, BlueskyResponseError)):
        return HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Bluesky returned an unavailable or invalid response.",
        )

    raise TypeError("Unsupported Bluesky error type.")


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
    existing_post = await service.get_existing_post(
        platform=post_in.platform,
        post_id=post_in.post_id,
    )
    if existing_post is not None:
        return existing_post

    collector = BlueskyCollector()
    try:
        verified_post = await collector.get_post(post_in.post_id)
    except (
        InvokeTimeoutError,
        BadRequestError,
        NetworkError,
        RateLimitExceededError,
        UnauthorizedError,
        BlueskyConfigurationError,
        BlueskyPostNotFound,
        BlueskyResponseError,
    ) as exc:
        raise _bluesky_http_error(exc) from exc
    finally:
        await collector.close()

    if (
        post_in.content != verified_post["content"]
        or (
            post_in.author is not None
            and post_in.author != verified_post["author"]
        )
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Submitted post text or author does not match Bluesky.",
        )

    verified_input = SocialMediaIngest(
        platform="Bluesky",
        post_id=verified_post["post_id"],
        author=verified_post["author"],
        content=verified_post["content"],
        post_timestamp=verified_post["post_timestamp"],
    )

    return await service.ingest_post(verified_input)


# ============================================================
# EXISTING: GET STORED SOCIAL MEDIA POSTS
# ============================================================

@router.get(
    "/posts",
    response_model=List[SocialMediaPostRead],
    dependencies=[Depends(require_roles([
        UserRole.MODERATOR,
        UserRole.ADMIN,
        UserRole.SUPER_ADMIN,
    ]))],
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
        max_length=100,
        description="Bluesky search keyword",
    ),
    limit: int = Query(
        10,
        gt=0,
        le=25,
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

    if not q.strip():
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Bluesky search query cannot be blank.",
        )

    collector = BlueskyCollector()

    # --------------------------------------------------------
    # Search Bluesky
    # --------------------------------------------------------

    try:
        bluesky_posts = await collector.search_posts(
            query=q,
            limit=limit,
        )
    except (
        InvokeTimeoutError,
        BadRequestError,
        NetworkError,
        RateLimitExceededError,
        UnauthorizedError,
        BlueskyConfigurationError,
        BlueskyResponseError,
    ) as exc:
        raise _bluesky_http_error(exc) from exc
    finally:
        await collector.close()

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