from fastapi import APIRouter, Depends, HTTPException, status
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import get_settings
from app.core.database import get_session
from app.repositories.monitoring_location_repository import MonitoringLocationRepository
from app.services.user_service import UserService
from app.schemas.user import (
    UserRead,
    UserUpdate,
    UserRoleUpdate,
    UserStatusUpdate,
)
from app.schemas.monitoring_location import (
    MonitoringLocationUpdate,
    MonitoringSettingsRead,
)
from app.models.monitoring_location import MonitoringLocation
from app.models.user import User
from app.models.role import UserRole
from app.api.deps import get_current_user, require_roles
from app.utils.time import utc_now

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me/monitoring-location", response_model=MonitoringSettingsRead)
async def get_my_monitoring_location(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Return only the authenticated user's private monitoring location."""
    if current_user.id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user ID is unavailable",
        )

    location = await MonitoringLocationRepository(session).get_for_user(
        current_user.id
    )
    return MonitoringSettingsRead(
        latitude=location.latitude if location else None,
        longitude=location.longitude if location else None,
        source=location.source if location else None,
        updated_at=location.updated_at if location else None,
        alert_radius_km=get_settings().COASTAL_ALERT_RADIUS_KM,
    )


@router.put("/me/monitoring-location", response_model=MonitoringSettingsRead)
async def update_my_monitoring_location(
    location_in: MonitoringLocationUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Save a GPS or manually selected location for this authenticated user."""
    if current_user.id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user ID is unavailable",
        )

    location = await MonitoringLocationRepository(session).save(
        MonitoringLocation(
            user_id=current_user.id,
            latitude=location_in.latitude,
            longitude=location_in.longitude,
            source=location_in.source,
            updated_at=utc_now(),
        )
    )
    return MonitoringSettingsRead(
        latitude=location.latitude,
        longitude=location.longitude,
        source=location.source,
        updated_at=location.updated_at,
        alert_radius_km=get_settings().COASTAL_ALERT_RADIUS_KM,
    )


@router.delete(
    "/me/monitoring-location",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_my_monitoring_location(
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Remove the authenticated user's saved location and disable proximity alerts."""
    if current_user.id is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authenticated user ID is unavailable",
        )
    await MonitoringLocationRepository(session).delete_for_user(
        current_user.id
    )


@router.get("/me", response_model=UserRead)
async def get_my_profile(current_user: User = Depends(get_current_user)):
    """Retrieve profile and reward coin balance of the currently logged-in user."""
    return current_user

@router.get("/leaderboard", response_model=List[UserRead])
async def get_coin_leaderboard(
    limit: int = 20,
    session: AsyncSession = Depends(get_session)
):
    """Retrieve top community members ranked by reward coins earned from verified hazard alerts."""
    service = UserService(session)
    return await service.get_leaderboard(limit=limit)

@router.get("/by-uuid/{user_uuid}", response_model=UserRead)
async def get_user_by_uuid(
    user_uuid: str,
    session: AsyncSession = Depends(get_session)
):
    """Retrieve user public profile by UUID."""
    service = UserService(session)
    return await service.get_user_by_uuid(user_uuid)

@router.put("/me", response_model=UserRead)
async def update_my_profile(
    update_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session)
):
    """Update profile information for the current user."""
    service = UserService(session)
    return await service.update_profile(current_user.id, update_data)

@router.get("/", response_model=List[UserRead], dependencies=[Depends(require_roles([UserRole.ADMIN, UserRole.SUPER_ADMIN]))])
async def list_all_users(
    skip: int = 0,
    limit: int = 100,
    session: AsyncSession = Depends(get_session)
):
    """List all registered users (Admin Only)."""
    service = UserService(session)
    return await service.list_users(skip=skip, limit=limit)

@router.put("/{user_id}/role", response_model=UserRead, dependencies=[Depends(require_roles([UserRole.ADMIN, UserRole.SUPER_ADMIN]))])
async def update_user_role(
    user_id: int,
    role_update: UserRoleUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Update a user's role under the administrator role-assignment policy."""
    service = UserService(session)
    return await service.update_user_role(user_id, role_update, current_user)


@router.patch(
    "/{user_id}/status",
    response_model=UserRead,
    dependencies=[Depends(require_roles([UserRole.SUPER_ADMIN]))],
)
async def update_user_status(
    user_id: int,
    status_update: UserStatusUpdate,
    current_user: User = Depends(get_current_user),
    session: AsyncSession = Depends(get_session),
):
    """Activate or deactivate a user account (Super Admin only)."""
    service = UserService(session)
    return await service.update_user_status(
        user_id,
        status_update,
        current_user,
    )
