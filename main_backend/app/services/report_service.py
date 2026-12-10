from typing import Optional, List

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.report_repository import ReportRepository
from app.repositories.weather_repository import WeatherRepository
from app.repositories.user_repository import UserRepository

from app.models.hazard_report import HazardReport
from app.models.report_media import ReportMedia
from app.models.role import ReportStatus, HazardType

from app.schemas.report import (
    ReportCreate,
    ReportVerificationUpdate,
)

from app.utils.hashing import (
    compute_perceptual_hash,
    hamming_distance,
)

from app.core.exceptions import ResourceNotFoundException
from app.services.correlation_service import CorrelationService


class ReportService:
    """Manage citizen hazard reports and verification."""

    def __init__(self, session: AsyncSession):
        self.session = session
        self.report_repo = ReportRepository(session)
        self.weather_repo = WeatherRepository(session)
        self.user_repo = UserRepository(session)

    # ========================================================
    # SUBMIT REPORT
    # ========================================================

    async def submit_report(
        self,
        user_id: int,
        report_in: ReportCreate,
    ) -> HazardReport:
        """Create, evaluate, and correlate a citizen report."""

        report = HazardReport(
            user_id=user_id,
            hazard_type=report_in.hazard_type,
            severity=report_in.severity,
            description=report_in.description,
            latitude=report_in.latitude,
            longitude=report_in.longitude,
            location_name=report_in.location_name,
            status=ReportStatus.AI_PROCESSING,
        )

        saved_report = await self.report_repo.create(report)

        # Run initial verification.
        saved_report = await self.run_baseline_verification(
            saved_report
        )

        # Stage 7: correlate reports that were not rejected.
        if saved_report.status != ReportStatus.REJECTED:
            correlation_service = CorrelationService(self.session)

            await correlation_service.correlate_hazard_report(
                saved_report
            )

        return saved_report

    # ========================================================
    # ATTACH MEDIA
    # ========================================================

    async def attach_media(
        self,
        report_id: int,
        media_url: str,
        media_bytes: Optional[bytes] = None,
        media_type: str = "image",
    ) -> ReportMedia:
        """Attach evidence and check for duplicate images."""

        report = await self.report_repo.get_by_id(report_id)

        if not report:
            raise ResourceNotFoundException(
                "HazardReport",
                str(report_id),
            )

        perceptual_hash = None
        is_duplicate = False

        if media_bytes:
            perceptual_hash = compute_perceptual_hash(
                media_bytes
            )

            recent_reports = (
                await self.report_repo.find_recent_in_area(
                    report.latitude,
                    report.longitude,
                    radius_km=15.0,
                    hours=24,
                )
            )

            for recent_report in recent_reports:
                if recent_report.id == report.id:
                    continue

                existing_media_list = (
                    await self.report_repo.get_media_by_report_id(
                        recent_report.id
                    )
                )

                for existing_media in existing_media_list:
                    if (
                        existing_media.perceptual_hash
                        and perceptual_hash
                    ):
                        distance = hamming_distance(
                            existing_media.perceptual_hash,
                            perceptual_hash,
                        )

                        if distance <= 6:
                            is_duplicate = True
                            break

                if is_duplicate:
                    break

        media = ReportMedia(
            report_id=report_id,
            media_url=media_url,
            media_type=media_type,
            perceptual_hash=perceptual_hash,
            is_duplicate=is_duplicate,
        )

        return await self.report_repo.add_media(media)

    # ========================================================
    # BASELINE VERIFICATION
    # ========================================================

    async def run_baseline_verification(
        self,
        report: HazardReport,
    ) -> HazardReport:
        """
        Calculate an initial confidence score using:
        - Citizen reputation
        - Stored weather observations
        - Nearby reports

        This is a heuristic score, not a calibrated probability.
        """

        confidence = 0.50

        # ----------------------------------------------------
        # 1. CITIZEN REPUTATION
        # ----------------------------------------------------

        user = await self.user_repo.get_by_id(
            report.user_id
        )

        if user:
            reputation_factor = (
                (user.trust_score / 100.0) * 0.20
            )
            confidence += reputation_factor - 0.10

        # ----------------------------------------------------
        # 2. WEATHER CROSS-VALIDATION
        # ----------------------------------------------------

        weather = await self.weather_repo.get_latest_weather_near(
            report.latitude,
            report.longitude,
            radius_km=50.0,
        )

        if weather:
            if (
                report.hazard_type == HazardType.CYCLONE
                and (weather.wind_speed or 0) > 40
            ):
                report.weather_validated = True
                confidence += 0.20

            elif (
                report.hazard_type == HazardType.HIGH_WAVE
                and (weather.wave_height or 0) > 2.5
            ):
                report.weather_validated = True
                confidence += 0.20

            elif (
                report.hazard_type == HazardType.COASTAL_FLOOD
                and (weather.rainfall or 0) > 30
            ):
                report.weather_validated = True
                confidence += 0.20

        # ----------------------------------------------------
        # 3. NEARBY CORROBORATING REPORTS
        # ----------------------------------------------------

        nearby_reports = (
            await self.report_repo.find_recent_in_area(
                report.latitude,
                report.longitude,
                radius_km=10.0,
                hours=6,
            )
        )

        corroborating_reports = [
            nearby_report
            for nearby_report in nearby_reports
            if (
                nearby_report.hazard_type == report.hazard_type
                and nearby_report.user_id != report.user_id
            )
        ]

        report.crowd_confidence_score = min(
            100.0,
            len(corroborating_reports) * 25.0,
        )

        confidence += len(corroborating_reports) * 0.10

        # ----------------------------------------------------
        # 4. NORMALIZE CONFIDENCE
        # ----------------------------------------------------

        confidence = max(
            0.0,
            min(1.0, confidence),
        )

        report.ai_confidence_score = round(
            confidence,
            2,
        )

        # ----------------------------------------------------
        # 5. SET REPORT STATUS
        # ----------------------------------------------------

        if report.ai_confidence_score >= 0.75:
            report.status = ReportStatus.VERIFIED

            if report.coins_rewarded == 0:
                coins = (
                    50
                    + (25 if report.weather_validated else 0)
                )

                report.coins_rewarded = coins

                await self.user_repo.update_reputation(
                    report.user_id,
                    was_verified=True,
                    reward_coins=coins,
                )

        elif report.ai_confidence_score >= 0.40:
            report.status = ReportStatus.NEEDS_HUMAN_REVIEW

        else:
            report.status = ReportStatus.REJECTED

        return await self.report_repo.update(report)

    # ========================================================
    # GET SINGLE REPORT
    # ========================================================

    async def get_report(
        self,
        report_id: int,
    ) -> HazardReport:
        """Retrieve a report by ID."""

        report = await self.report_repo.get_by_id(
            report_id
        )

        if not report:
            raise ResourceNotFoundException(
                "HazardReport",
                str(report_id),
            )

        return report

    # ========================================================
    # GET REPORT WITH MEDIA
    # ========================================================

    async def get_report_with_media(
        self,
        report_id: int,
    ) -> dict:
        """Retrieve a report and its associated media."""

        report = await self.get_report(report_id)

        media = await self.report_repo.get_media_by_report_id(
            report_id
        )

        return {
            "id": report.id,
            "user_id": report.user_id,
            "hazard_type": report.hazard_type,
            "severity": report.severity,
            "description": report.description,
            "latitude": report.latitude,
            "longitude": report.longitude,
            "location_name": report.location_name,
            "status": report.status,
            "ai_confidence_score": report.ai_confidence_score,
            "crowd_confidence_score": (
                report.crowd_confidence_score
            ),
            "weather_validated": report.weather_validated,
            "coins_rewarded": report.coins_rewarded,
            "moderator_notes": report.moderator_notes,
            "created_at": report.created_at,
            "updated_at": report.updated_at,
            "media": media,
        }

    # ========================================================
    # GET CITIZEN REPORTS
    # ========================================================

    async def get_user_reports(
        self,
        user_id: int,
        skip: int = 0,
        limit: int = 100,
    ) -> List[dict]:
        """Retrieve a citizen's reports with media."""

        all_reports = await self.report_repo.list_reports(
            skip=0,
            limit=10000,
        )

        user_reports = [
            report
            for report in all_reports
            if report.user_id == user_id
        ]

        user_reports = user_reports[
            skip: skip + limit
        ]

        results = []

        for report in user_reports:
            media = (
                await self.report_repo.get_media_by_report_id(
                    report.id
                )
            )

            results.append(
                {
                    "id": report.id,
                    "user_id": report.user_id,
                    "hazard_type": report.hazard_type,
                    "severity": report.severity,
                    "description": report.description,
                    "latitude": report.latitude,
                    "longitude": report.longitude,
                    "location_name": report.location_name,
                    "status": report.status,
                    "ai_confidence_score": (
                        report.ai_confidence_score
                    ),
                    "crowd_confidence_score": (
                        report.crowd_confidence_score
                    ),
                    "weather_validated": (
                        report.weather_validated
                    ),
                    "coins_rewarded": report.coins_rewarded,
                    "moderator_notes": report.moderator_notes,
                    "created_at": report.created_at,
                    "updated_at": report.updated_at,
                    "media": media,
                }
            )

        return results

    # ========================================================
    # MANUAL MODERATOR VERIFICATION
    # ========================================================

    async def verify_report_manual(
        self,
        report_id: int,
        moderator_user_id: int,
        update: ReportVerificationUpdate,
    ) -> HazardReport:
        """Allow a moderator to verify, reject, or flag a report."""

        report = await self.get_report(report_id)

        report.status = update.status
        report.moderator_notes = update.moderator_notes
        report.verified_by_user_id = moderator_user_id

        # ----------------------------------------------------
        # VERIFIED REPORT
        # ----------------------------------------------------

        if update.status == ReportStatus.VERIFIED:
            if report.coins_rewarded == 0:
                coins = (
                    50
                    + (25 if report.weather_validated else 0)
                )

                report.coins_rewarded = coins

                await self.user_repo.update_reputation(
                    report.user_id,
                    was_verified=True,
                    reward_coins=coins,
                )
            else:
                await self.user_repo.update_reputation(
                    report.user_id,
                    was_verified=True,
                    reward_coins=0,
                )

        # ----------------------------------------------------
        # REJECTED REPORT
        # ----------------------------------------------------

        elif update.status == ReportStatus.REJECTED:
            await self.user_repo.update_reputation(
                report.user_id,
                was_verified=False,
                reward_coins=0,
            )

        # ----------------------------------------------------
        # SAVE REPORT
        # ----------------------------------------------------

        return await self.report_repo.update(report)