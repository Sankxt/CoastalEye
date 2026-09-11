from fastapi import APIRouter, Depends, Query, status
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_session
from app.services.news_service import NewsService
from app.schemas.news import NewsArticleRead, NewsArticleCreate
from app.models.role import HazardType

router = APIRouter(prefix="/news", tags=["Hazardous Coastal News"])

@router.post("/ingest", response_model=NewsArticleRead, status_code=status.HTTP_201_CREATED)
async def ingest_news_article(
    article_in: NewsArticleCreate,
    session: AsyncSession = Depends(get_session)
):
    """Ingest and automatically parse a coastal hazard news article with NLP."""
    service = NewsService(session)
    return await service.ingest_news_article(article_in)

@router.get("/articles", response_model=List[NewsArticleRead])
async def list_news_articles(
    hazard_type: Optional[HazardType] = None,
    breaking_only: bool = False,
    limit: int = Query(50, gt=0, le=200),
    session: AsyncSession = Depends(get_session)
):
    """Fetch analyzed hazardous news articles and breaking bulletins."""
    service = NewsService(session)
    return await service.get_news(hazard_type=hazard_type, breaking_only=breaking_only, limit=limit)
