from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, desc
from app.models.news_article import NewsArticle
from app.models.role import HazardType

class NewsRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_url(self, url: str) -> Optional[NewsArticle]:
        statement = select(NewsArticle).where(NewsArticle.article_url == url)
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def save_article(self, article: NewsArticle) -> NewsArticle:
        self.session.add(article)
        await self.session.commit()
        await self.session.refresh(article)
        return article

    async def get_recent_articles(
        self, 
        hazard_type: Optional[HazardType] = None, 
        breaking_only: bool = False,
        limit: int = 50
    ) -> List[NewsArticle]:
        statement = select(NewsArticle).order_by(desc(NewsArticle.created_at))
        if hazard_type:
            statement = statement.where(NewsArticle.detected_hazard == hazard_type)
        if breaking_only:
            statement = statement.where(NewsArticle.is_breaking == True)
        statement = statement.limit(limit)
        result = await self.session.execute(statement)
        return list(result.scalars().all())
