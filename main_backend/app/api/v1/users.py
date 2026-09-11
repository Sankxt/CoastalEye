from fastapi import APIRouter, Depends, status
from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_session
from app.services.user_service import UserService
from app.schemas.user import UserRead, UserUpdate, UserRoleUpdate
from app.models.user import User
from app.models.role import UserRole
from app.api.deps import get_current_user, require_roles

router = APIRouter(prefix="/users", tags=["Users"])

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
    session: AsyncSession = Depends(get_session)
):
    """Update role for a specific user (Admin Only)."""
    service = UserService(session)
    return await service.update_user_role(user_id, role_update)
