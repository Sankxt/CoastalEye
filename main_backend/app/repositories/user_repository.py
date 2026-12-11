from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, desc
from app.models.user import User
from app.models.role import UserRole
from app.utils.time import utc_now_naive

class UserRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, user_id: int) -> Optional[User]:
        statement = select(User).where(User.id == user_id)
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def get_by_id_for_update(self, user_id: int) -> Optional[User]:
        statement = (
            select(User)
            .where(User.id == user_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def get_by_uuid(self, user_uuid: str) -> Optional[User]:
        statement = select(User).where(User.uuid == user_uuid)
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Optional[User]:
        statement = select(User).where(User.email == email.lower())
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def create(self, user: User) -> User:
        user.email = user.email.lower()
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def update(self, user: User) -> User:
        user.updated_at = utc_now_naive()
        self.session.add(user)
        await self.session.commit()
        await self.session.refresh(user)
        return user

    async def list_all(self, skip: int = 0, limit: int = 100) -> List[User]:
        statement = select(User).offset(skip).limit(limit)
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def get_leaderboard(self, limit: int = 20) -> List[User]:
        statement = select(User).order_by(desc(User.coins)).limit(limit)
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def update_reputation(self, user_id: int, was_verified: bool, reward_coins: int = 0) -> Optional[User]:
        user = await self.get_by_id(user_id)
        if not user:
            return None
        user.total_reports += 1
        if was_verified:
            user.verified_reports += 1
            user.coins += reward_coins
        
        # Calculate reputation trust score: 0 to 100
        if user.total_reports > 0:
            ratio = (user.verified_reports / user.total_reports) * 100.0
            weight = min(1.0, user.total_reports / 10.0)
            user.trust_score = round(50.0 * (1 - weight) + ratio * weight, 2)
            
        return await self.update(user)
