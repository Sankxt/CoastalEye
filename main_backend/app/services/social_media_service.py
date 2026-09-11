from typing import List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.social_repository import SocialRepository
from app.models.social_media import SocialMediaPost
from app.models.role import HazardType
from app.schemas.social_media import SocialMediaIngest
from app.ai.nlp_news_social.ner_location_extractor import extract_coastal_location
from app.ai.nlp_news_social.hazard_classifier import classify_hazard_text
from app.ai.nlp_news_social.urgency_scorer import score_urgency_and_severity
from app.utils.time import utc_now

class SocialMediaService:
    def __init__(self, session: AsyncSession):
        self.social_repo = SocialRepository(session)

    async def ingest_post(self, post_in: SocialMediaIngest) -> SocialMediaPost:
        hazard_type = classify_hazard_text(post_in.content)
        loc_name, lat, lon = extract_coastal_location(post_in.content)
        urgency, severity, _ = score_urgency_and_severity(post_in.content)

        post = SocialMediaPost(
            platform=post_in.platform,
            post_id=post_in.post_id,
            author=post_in.author,
            content=post_in.content,
            detected_hazard=hazard_type,
            extracted_location=loc_name,
            latitude=lat,
            longitude=lon,
            sentiment_score=-0.4 if urgency > 0.5 else 0.0,
            urgency_score=urgency,
            severity=severity,
            post_timestamp=post_in.post_timestamp or utc_now()
        )
        return await self.social_repo.save_post(post)

    async def get_posts(
        self, 
        hazard_type: Optional[HazardType] = None, 
        limit: int = 50
    ) -> List[SocialMediaPost]:
        return await self.social_repo.get_recent_posts(hazard_type=hazard_type, limit=limit)
