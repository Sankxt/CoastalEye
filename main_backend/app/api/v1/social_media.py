from fastapi import APIRouter, Depends, Query, status
from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.core.database import get_session
from app.services.social_media_service import SocialMediaService
from app.schemas.social_media import SocialMediaPostRead, SocialMediaIngest
from app.models.role import HazardType

router = APIRouter(prefix="/social-media", tags=["Social Media Hazard Signals"])

@router.post("/ingest", response_model=SocialMediaPostRead, status_code=status.HTTP_201_CREATED)
async def ingest_social_post(
    post_in: SocialMediaIngest,
    session: AsyncSession = Depends(get_session)
):
    """Ingest and automatically classify a public social media post with NLP."""
    service = SocialMediaService(session)
    return await service.ingest_post(post_in)

@router.get("/posts", response_model=List[SocialMediaPostRead])
async def list_social_posts(
    hazard_type: Optional[HazardType] = None,
    limit: int = Query(50, gt=0, le=200),
    session: AsyncSession = Depends(get_session)
):
    """List recent hazardous social media signals."""
    service = SocialMediaService(session)
    return await service.get_posts(hazard_type=hazard_type, limit=limit)
