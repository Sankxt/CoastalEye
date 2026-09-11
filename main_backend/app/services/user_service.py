from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.user_repository import UserRepository
from app.models.user import User
from app.models.role import UserRole
from app.schemas.user import UserUpdate, UserRoleUpdate
from app.core.exceptions import ResourceNotFoundException

class UserService:
    def __init__(self, session: AsyncSession):
        self.user_repo = UserRepository(session)

    async def get_user_by_id(self, user_id: int) -> User:
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise ResourceNotFoundException("User", str(user_id))
        return user

    async def get_user_by_uuid(self, user_uuid: str) -> User:
        user = await self.user_repo.get_by_uuid(user_uuid)
        if not user:
            raise ResourceNotFoundException("User", user_uuid)
        return user

    async def update_profile(self, user_id: int, update_data: UserUpdate) -> User:
        user = await self.get_user_by_id(user_id)
        if update_data.full_name is not None:
            user.full_name = update_data.full_name
        if update_data.phone_number is not None:
            user.phone_number = update_data.phone_number
        return await self.user_repo.update(user)

    async def update_user_role(self, user_id: int, role_update: UserRoleUpdate) -> User:
        user = await self.get_user_by_id(user_id)
        user.role = role_update.role
        return await self.user_repo.update(user)

    async def list_users(self, skip: int = 0, limit: int = 100) -> List[User]:
        return await self.user_repo.list_all(skip=skip, limit=limit)

    async def get_leaderboard(self, limit: int = 20) -> List[User]:
        return await self.user_repo.get_leaderboard(limit=limit)
