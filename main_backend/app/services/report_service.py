from typing import Optional, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.report_repository import ReportRepository
from app.repositories.weather_repository import WeatherRepository
from app.repositories.user_repository import UserRepository
from app.models.hazard_report import HazardReport
from app.models.report_media import ReportMedia
from app.models.role import ReportStatus, HazardType
from app.schemas.report import ReportCreate, ReportVerificationUpdate
from app.utils.hashing import compute_perceptual_hash, hamming_distance
from app.core.exceptions import ResourceNotFoundException

class ReportService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.report_repo = ReportRepository(session)
        self.weather_repo = WeatherRepository(session)
        self.user_repo = UserRepository(session)

    async def submit_report(self, user_id: int, report_in: ReportCreate) -> HazardReport:
        # Create base report
        report = HazardReport(
            user_id=user_id,
            hazard_type=report_in.hazard_type,
            severity=report_in.severity,
            description=report_in.description,
            latitude=report_in.latitude,
            longitude=report_in.longitude,
            location_name=report_in.location_name,
            status=ReportStatus.AI_PROCESSING
        )
        saved_report = await self.report_repo.create(report)
        
        # Run synchronous baseline verification and crowd correlation
        await self.run_baseline_verification(saved_report)
        return saved_report

    async def attach_media(
        self, 
        report_id: int, 
        media_url: str, 
        media_bytes: Optional[bytes] = None,
        media_type: str = "image"
    ) -> ReportMedia:
        report = await self.report_repo.get_by_id(report_id)
        if not report:
            raise ResourceNotFoundException("HazardReport", str(report_id))

        p_hash = None
        is_duplicate = False
        if media_bytes:
            p_hash = compute_perceptual_hash(media_bytes)
            # Check for duplicate images in nearby reports (last 24h)
            recent_reports = await self.report_repo.find_recent_in_area(
                report.latitude, report.longitude, radius_km=15.0, hours=24
            )
            for r in recent_reports:
                if r.id == report.id:
                    continue
                medias = await self.report_repo.get_media_by_report_id(r.id)
                for m in medias:
                    if m.perceptual_hash and p_hash:
                        dist = hamming_distance(m.perceptual_hash, p_hash)
                        if dist <= 6: # Standard perceptual duplicate threshold
                            is_duplicate = True
                            break

        media = ReportMedia(
            report_id=report_id,
            media_url=media_url,
            media_type=media_type,
            perceptual_hash=p_hash,
            is_duplicate=is_duplicate
        )
        return await self.report_repo.add_media(media)

    async def run_baseline_verification(self, report: HazardReport) -> HazardReport:
        """Calculate initial confidence score based on Weather, User Reputation, and Crowd Clustering."""
        confidence = 0.50

        # 1. User Reputation Factor (0.0 to 0.20)
        user = await self.user_repo.get_by_id(report.user_id)
        if user:
            reputation_factor = (user.trust_score / 100.0) * 0.20
            confidence += (reputation_factor - 0.10)

        # 2. Weather Cross-Validation Factor (+0.15 / -0.15)
        weather = await self.weather_repo.get_latest_weather_near(report.latitude, report.longitude, radius_km=50.0)
        if weather:
            if report.hazard_type == HazardType.CYCLONE and (weather.wind_speed or 0) > 40:
                report.weather_validated = True
                confidence += 0.20
            elif report.hazard_type == HazardType.HIGH_WAVE and (weather.wave_height or 0) > 2.5:
                report.weather_validated = True
                confidence += 0.20
            elif report.hazard_type == HazardType.COASTAL_FLOOD and (weather.rainfall or 0) > 30:
                report.weather_validated = True
                confidence += 0.20

        # 3. Crowdsourcing Correlation Factor (Independent nearby reports in last 6 hours)
        nearby_reports = await self.report_repo.find_recent_in_area(
            report.latitude, report.longitude, radius_km=10.0, hours=6
        )
        corroborating = [r for r in nearby_reports if r.hazard_type == report.hazard_type and r.user_id != report.user_id]
        crowd_score = min(100.0, len(corroborating) * 25.0)
        report.crowd_confidence_score = crowd_score
        confidence += (len(corroborating) * 0.10)

        # Normalize confidence to [0.0, 1.0]
        confidence = max(0.0, min(1.0, confidence))
        report.ai_confidence_score = round(confidence, 2)

        # Update lifecycle status
        if report.ai_confidence_score >= 0.75:
            report.status = ReportStatus.VERIFIED
            # Award coins to reporting citizen
            if report.coins_rewarded == 0:
                coins = 50 + (25 if report.weather_validated else 0)
                report.coins_rewarded = coins
                await self.user_repo.update_reputation(report.user_id, was_verified=True, reward_coins=coins)
        elif report.ai_confidence_score >= 0.40:
            report.status = ReportStatus.NEEDS_HUMAN_REVIEW
        else:
            report.status = ReportStatus.REJECTED

        return await self.report_repo.update(report)

    async def get_report(self, report_id: int) -> HazardReport:
        report = await self.report_repo.get_by_id(report_id)
        if not report:
            raise ResourceNotFoundException("HazardReport", str(report_id))
        return report

    async def verify_report_manual(
        self, 
        report_id: int, 
        moderator_user_id: int, 
        update: ReportVerificationUpdate
    ) -> HazardReport:
        report = await self.get_report(report_id)
        report.status = update.status
        report.moderator_notes = update.moderator_notes
        report.verified_by_user_id = moderator_user_id

        # Update user reputation and reward coins
        if update.status == ReportStatus.VERIFIED:
            if report.coins_rewarded == 0:
                coins = 50 + (25 if report.weather_validated else 0)
                report.coins_rewarded = coins
                await self.user_repo.update_reputation(report.user_id, was_verified=True, reward_coins=coins)
            else:
                await self.user_repo.update_reputation(report.user_id, was_verified=True, reward_coins=0)
        elif update.status == ReportStatus.REJECTED:
            await self.user_repo.update_reputation(report.user_id, was_verified=False, reward_coins=0)

        return await self.report_repo.update(report)
