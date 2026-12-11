
from typing import List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from sqlmodel import select, desc

from app.models.social_media import SocialMediaPost
from app.models.role import HazardType
from datetime import datetime


class SocialRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def save_post(
        self,
        post: SocialMediaPost,
    ) -> SocialMediaPost:
        self.session.add(post)

        try:
            await self.session.commit()
        except IntegrityError:
            await self.session.rollback()
            existing_post = await self.get_post_by_platform_and_id(
                platform=post.platform,
                post_id=post.post_id,
            )
            if existing_post is None:
                raise
            return existing_post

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

    async def get_expired_posts(
        self,
        expires_at: datetime,
        limit: int = 500,
    ) -> List[SocialMediaPost]:
        statement = (
            select(SocialMediaPost)
            .where(
                SocialMediaPost.retention_expires_at <= expires_at,
                SocialMediaPost.content_purged_at.is_(None),
            )
            .order_by(SocialMediaPost.retention_expires_at)
            .limit(max(1, limit))
        )
        result = await self.session.execute(statement)
        return list(result.scalars().all())
