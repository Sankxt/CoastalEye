from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.user_repository import UserRepository
from app.models.user import User
from app.models.role import UserRole
from app.models.audit_log import AuditLog
from app.schemas.user import UserUpdate, UserRoleUpdate, UserStatusUpdate
from app.core.exceptions import PermissionDeniedException, ResourceNotFoundException
from app.utils.time import utc_now_naive

class UserService:
    def __init__(self, session: AsyncSession):
        self.session = session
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

    async def update_user_role(
        self,
        user_id: int,
        role_update: UserRoleUpdate,
        actor: User,
    ) -> User:
        user = await self.get_user_by_id(user_id)

        if actor.id == user.id:
            raise PermissionDeniedException("You cannot change your own role.")

        protected_roles = {UserRole.ADMIN, UserRole.SUPER_ADMIN}
        if actor.role == UserRole.ADMIN and (
            role_update.role in protected_roles
            or user.role in protected_roles
        ):
            raise PermissionDeniedException(
                "Only a super administrator can assign or modify administrator roles."
            )

        if user.role == role_update.role:
            return user

        previous_role = user.role.value
        user.role = role_update.role
        user.updated_at = utc_now_naive()
        self.session.add(user)
        self.session.add(AuditLog(
            actor_user_id=actor.id,
            action="UPDATE_USER_ROLE",
            target_entity="User",
            entity_id=str(user.id),
            previous_state_json=previous_role,
            new_state_json=role_update.role.value,
        ))
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def update_user_status(
        self,
        user_id: int,
        status_update: UserStatusUpdate,
        actor: User,
    ) -> User:
        user = await self.get_user_by_id(user_id)

        if actor.id == user.id and not status_update.is_active:
            raise PermissionDeniedException(
                "You cannot deactivate your own account."
            )

        if user.is_active == status_update.is_active:
            return user

        previous_status = "ACTIVE" if user.is_active else "INACTIVE"
        new_status = "ACTIVE" if status_update.is_active else "INACTIVE"
        user.is_active = status_update.is_active
        user.updated_at = utc_now_naive()
        self.session.add(user)
        self.session.add(AuditLog(
            actor_user_id=actor.id,
            action="UPDATE_USER_STATUS",
            target_entity="User",
            entity_id=str(user.id),
            previous_state_json=previous_status,
            new_state_json=new_status,
        ))
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def list_users(self, skip: int = 0, limit: int = 100) -> List[User]:
        return await self.user_repo.list_all(skip=skip, limit=limit)

    async def get_leaderboard(self, limit: int = 20) -> List[User]:
        return await self.user_repo.get_leaderboard(limit=limit)
