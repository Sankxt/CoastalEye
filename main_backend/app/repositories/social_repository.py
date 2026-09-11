from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, desc
from app.models.social_media import SocialMediaPost
from app.models.role import HazardType

class SocialRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def save_post(self, post: SocialMediaPost) -> SocialMediaPost:
        self.session.add(post)
        await self.session.commit()
        await self.session.refresh(post)
        return post

    async def get_recent_posts(
        self, 
        hazard_type: Optional[HazardType] = None, 
        limit: int = 50
    ) -> List[SocialMediaPost]:
        statement = select(SocialMediaPost).order_by(desc(SocialMediaPost.created_at))
        if hazard_type:
            statement = statement.where(SocialMediaPost.detected_hazard == hazard_type)
        statement = statement.limit(limit)
        result = await self.session.execute(statement)
        return list(result.scalars().all())
