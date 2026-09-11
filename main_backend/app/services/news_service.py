from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.news_repository import NewsRepository
from app.models.news_article import NewsArticle
from app.models.role import HazardType
from app.schemas.news import NewsArticleCreate
from app.ai.nlp_news_social.ner_location_extractor import extract_coastal_location
from app.ai.nlp_news_social.hazard_classifier import classify_hazard_text
from app.ai.nlp_news_social.urgency_scorer import score_urgency_and_severity
from app.utils.time import utc_now

class NewsService:
    def __init__(self, session: AsyncSession):
        self.news_repo = NewsRepository(session)

    async def ingest_news_article(self, article_in: NewsArticleCreate) -> NewsArticle:
        # Check if already present
        existing = await self.news_repo.get_by_url(article_in.article_url)
        if existing:
            return existing

        full_text = f"{article_in.title} {article_in.content_snippet}"
        hazard_type = classify_hazard_text(full_text)
        loc_name, lat, lon = extract_coastal_location(full_text)
        urgency, severity, is_breaking = score_urgency_and_severity(full_text)

        article = NewsArticle(
            title=article_in.title,
            source_publisher=article_in.source_publisher,
            article_url=article_in.article_url,
            content_snippet=article_in.content_snippet,
            detected_hazard=hazard_type,
            extracted_location=loc_name,
            latitude=lat,
            longitude=lon,
            urgency_score=urgency,
            severity=severity,
            is_breaking=is_breaking,
            published_at=article_in.published_at or utc_now()
        )
        return await self.news_repo.save_article(article)

    async def get_news(
        self, 
        hazard_type: Optional[HazardType] = None, 
        breaking_only: bool = False,
        limit: int = 50
    ) -> List[NewsArticle]:
        return await self.news_repo.get_recent_articles(hazard_type=hazard_type, breaking_only=breaking_only, limit=limit)
