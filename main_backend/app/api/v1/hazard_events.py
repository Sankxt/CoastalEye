from fastapi import APIRouter, Depends, HTTPException, status
from typing import List

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_session

from app.models.user import User
from app.models.role import UserRole

from app.api.deps import get_current_user, require_roles

from app.schemas.hazard_event import (
    HazardEventRead,
    EventSourceRead,
    HazardEventModerationUpdate,
)

from app.services.hazard_event_service import HazardEventService

router = APIRouter(
    prefix="/hazard-events",
    tags=["Hazard Events"],
)


MODERATOR_ROLES = [
    UserRole.MODERATOR,
    UserRole.ADMIN,
    UserRole.SUPER_ADMIN,
]


@router.get(
    "/nearby",
    response_model=List[HazardEventRead],
)
async def list_nearby_hazard_events(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """List verified events near the authenticated user's saved location."""
    if current_user.id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user ID is unavailable",
        )

    service = HazardEventService(session)
    return await service.list_nearby_verified_events(current_user.id)


@router.get(
    "/",
    response_model=List[HazardEventRead],
)
async def list_hazard_events(
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    List recently detected correlated hazard events.
    """

    if limit < 1 or limit > 100:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Limit must be between 1 and 100",
        )

    service = HazardEventService(session)

    if current_user.role not in MODERATOR_ROLES:
        if current_user.id is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authenticated user ID is unavailable",
            )
        return await service.list_nearby_verified_events(current_user.id)

    return await service.list_events(limit=limit)


@router.get(
    "/{event_id}",
    response_model=HazardEventRead,
    dependencies=[Depends(require_roles(MODERATOR_ROLES))],
)
async def get_hazard_event(
    event_id: int,
    session: AsyncSession = Depends(get_session),
):
    """
    Retrieve a correlated hazard event by ID.
    """

    service = HazardEventService(session)

    try:
        return await service.get_event(event_id)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )


@router.get(
    "/{event_id}/sources",
    response_model=List[EventSourceRead],
    dependencies=[Depends(require_roles(MODERATOR_ROLES))],
)
async def get_hazard_event_sources(
    event_id: int,
    session: AsyncSession = Depends(get_session),
):
    """
    Retrieve all evidence sources linked to a hazard event.
    """

    service = HazardEventService(session)

    try:
        return await service.get_event_sources(event_id)

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )


# ============================================================
# MODERATOR WORKFLOW
# ============================================================


@router.put(
    "/{event_id}/review",
    response_model=HazardEventRead,
    dependencies=[Depends(require_roles(MODERATOR_ROLES))],
)
async def review_hazard_event(
    event_id: int,
    moderation: HazardEventModerationUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Move a detected hazard event into moderator review.

    Workflow:

        DETECTED
            ↓
        UNDER_REVIEW

    Available to moderators, admins and super admins.
    """

    service = HazardEventService(session)

    try:
        return await service.moderate_event(
            event_id=event_id,
            status="UNDER_REVIEW",
            moderator_notes=moderation.moderator_notes,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )


@router.put(
    "/{event_id}/verify",
    response_model=HazardEventRead,
    dependencies=[Depends(require_roles(MODERATOR_ROLES))],
)
async def verify_hazard_event(
    event_id: int,
    moderation: HazardEventModerationUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Verify a correlated hazard event.

    Available to moderators, admins and super admins.
    """

    service = HazardEventService(session)

    try:
        return await service.verify_event(
            event_id=event_id,
            moderator_notes=moderation.moderator_notes,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )


@router.put(
    "/{event_id}/reject",
    response_model=HazardEventRead,
    dependencies=[Depends(require_roles(MODERATOR_ROLES))],
)
async def reject_hazard_event(
    event_id: int,
    moderation: HazardEventModerationUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """
    Reject a correlated hazard event.

    Available to moderators, admins and super admins.
    """

    service = HazardEventService(session)

    try:
        return await service.reject_event(
            event_id=event_id,
            moderator_notes=moderation.moderator_notes,
        )

    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        )
