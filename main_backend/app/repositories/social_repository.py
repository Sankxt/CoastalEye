
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, desc

from app.models.social_media import SocialMediaPost
from app.models.role import HazardType


class SocialRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def save_post(
        self,
        post: SocialMediaPost,
    ) -> SocialMediaPost:
        self.session.add(post)

        await self.session.commit()
        await self.session.refresh(post)

        return post

    async def get_post_by_platform_and_id(
        self,
        platform: str,
        post_id: str,
    ) -> Optional[SocialMediaPost]:
        statement = select(SocialMediaPost).where(
            SocialMediaPost.platform == platform,
            SocialMediaPost.post_id == post_id,
        )

        result = await self.session.execute(statement)

        return result.scalar_one_or_none()

    async def get_recent_posts(
        self,
        hazard_type: Optional[HazardType] = None,
        limit: int = 50,
    ) -> List[SocialMediaPost]:
        safe_limit = max(1, limit)

        statement = select(SocialMediaPost)

        if hazard_type is not None:
            statement = statement.where(
                SocialMediaPost.detected_hazard == hazard_type
            )

        statement = statement.order_by(
            desc(SocialMediaPost.created_at)
        ).limit(safe_limit)

        result = await self.session.execute(statement)

        return list(result.scalars().all())
