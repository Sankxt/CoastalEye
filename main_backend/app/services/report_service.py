import json
import logging
import re
from difflib import SequenceMatcher
from typing import Optional, List, Any
from datetime import datetime, time, timedelta
from uuid import uuid4

from sqlalchemy import func, select, desc
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.report_verification.verifier import ReportVerifierAI
from app.ai.report_verification.stages import (
    aggregate_evidence,
    analyze_image,
    analyze_report_text,
    validate_geography,
    validate_temporal,
)
from app.core.config import get_settings
from app.models.role import UserRole
from app.repositories.report_repository import ReportRepository
from app.repositories.weather_repository import WeatherRepository
from app.repositories.user_repository import UserRepository

from app.models.hazard_report import HazardReport
from app.models.report_media import ReportMedia
from app.models.report_verification_run import ReportVerificationRun
from app.models.audit_log import AuditLog
from app.models.role import ReportStatus, HazardType

from app.schemas.report import (
    ReportCreate,
    ReportVerificationUpdate,
)

from app.utils.hashing import (
    calculate_sha256,
    compute_perceptual_hash,
    hamming_distance,
)
from app.utils.geo import haversine_distance_km
from app.utils.time import ensure_utc, utc_now, utc_now_naive

from app.core.exceptions import (
    RateLimitExceededException,
    ResourceNotFoundException,
    ValidationException,
)
from app.services.correlation_service import CorrelationService

logger = logging.getLogger(__name__)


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

        now = utc_now()
        user = await self.user_repo.get_by_id(user_id)
        if not user:
            raise ResourceNotFoundException("User", str(user_id))

        if user.role == UserRole.CITIZEN and not user.is_email_verified:
            user = await self.user_repo.get_by_id_for_update(user_id)
            if not user:
                raise ResourceNotFoundException("User", str(user_id))

            if user.role == UserRole.CITIZEN and not user.is_email_verified:
                day_start = datetime.combine(
                    now.date(),
                    time.min,
                )
                day_end = day_start + timedelta(days=1)
                report_count = await self.report_repo.count_user_reports_between(
                    user_id,
                    day_start,
                    day_end,
                )
                if report_count >= 3:
                    raise RateLimitExceededException(
                        "Unverified citizens can submit up to 3 reports per UTC day."
                    )

        report = HazardReport(
            user_id=user_id,
            report_number=f"CE-{now:%Y%m%d}-{uuid4().hex[:8].upper()}",
            title=report_in.title,
            hazard_type=report_in.hazard_type,
            severity=report_in.severity,
            description=report_in.description,
            latitude=report_in.latitude,
            longitude=report_in.longitude,
            location_name=report_in.location_name,
            location_accuracy=report_in.location_accuracy,
            incident_datetime=(
                ensure_utc(report_in.incident_datetime).replace(tzinfo=None)
                if report_in.incident_datetime is not None
                else None
            ),
            status=ReportStatus.SUBMITTED,
            created_at=now.replace(tzinfo=None),
            updated_at=now.replace(tzinfo=None),
        )

        saved_report = await self.report_repo.create(report)
        self.session.add(AuditLog(
            actor_user_id=user_id,
            action="SUBMIT_REPORT",
            target_entity="HazardReport",
            entity_id=str(saved_report.id),
            previous_state_json=None,
            new_state_json=ReportStatus.SUBMITTED.value,
        ))
        await self.session.commit()

        saved_report = await self.run_multistage_verification(saved_report)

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
        storage_key: str = "",
        original_filename: str = "",
        mime_type: str = "",
        file_size: int = 0,
    ) -> ReportMedia:
        """Attach evidence, record image metadata, and refresh verification."""

        report = await self.report_repo.get_by_id(report_id)

        if not report:
            raise ResourceNotFoundException(
                "HazardReport",
                str(report_id),
            )

        image_metadata = (
            analyze_image(media_bytes)
            if media_type == "image"
            else {
                "status": "UNSUPPORTED_MEDIA_TYPE",
                "explanation": "The configured image analysis pipeline does not inspect video frames.",
            }
        )
        perceptual_hash = (
            compute_perceptual_hash(media_bytes)
            if media_bytes and media_type == "image"
            else None
        )

        media = ReportMedia(
            report_id=report_id,
            media_url=media_url,
            media_type=media_type,
            storage_key=storage_key,
            original_filename=original_filename,
            mime_type=mime_type,
            file_size=file_size,
            file_hash=calculate_sha256(media_bytes) if media_bytes else None,
            perceptual_hash=perceptual_hash,
            cv_labels=json.dumps(image_metadata),
        )

        saved_media = await self.report_repo.add_media(media)
        duplicate_matches = await self._find_possible_duplicates(report)
        saved_media.is_duplicate = any(
            saved_media.id in match["matching_media_ids"]
            for match in duplicate_matches
        )
        self.session.add(saved_media)
        await self.session.commit()
        return saved_media

    async def _calculate_baseline_evidence(
        self,
        report: HazardReport,
        media: Optional[List[ReportMedia]] = None,
        possible_duplicates: Optional[List[dict[str, Any]]] = None,
    ) -> dict[str, Any]:
        user = await self.user_repo.get_by_id(report.user_id)
        weather = await self.weather_repo.get_latest_weather_near(
            report.latitude,
            report.longitude,
            radius_km=50.0,
        )
        nearby_reports = await self.report_repo.find_recent_in_area(
            report.latitude,
            report.longitude,
            radius_km=10.0,
            hours=6,
            hazard_type=report.hazard_type,
        )
        corroborating_reports = [
            item
            for item in nearby_reports
            if item.id != report.id and item.user_id != report.user_id
        ]
        report.crowd_confidence_score = min(
            100.0,
            len(corroborating_reports) * 25.0,
        )
        weather_data = (
            {
                "wind_speed": weather.wind_speed,
                "pressure": weather.pressure,
                "rainfall": weather.rainfall,
                "wave_height": weather.wave_height,
            }
            if weather
            else None
        )
        verification = ReportVerifierAI().compute_verification_score(
            hazard_type=report.hazard_type,
            user_trust_score=user.trust_score if user else 50.0,
            weather_data=weather_data,
            corroborating_reports_count=len(corroborating_reports),
            has_media=bool(media),
            is_duplicate_media=bool(possible_duplicates),
            is_reporter_verified=bool(user and user.is_email_verified),
        )
        return {
            "confidence_score": verification["confidence_score"],
            "recommended_status": verification["status"].value,
            "weather_supported": verification["weather_supported"],
            "weather_penalty": verification["weather_penalty"],
            "crowd_corroborations": len(corroborating_reports),
            "is_duplicate_media": bool(possible_duplicates),
            "method": "existing rule-based ReportVerifierAI baseline",
        }

    async def run_multistage_verification(
        self,
        report: HazardReport,
        requested_by_user_id: Optional[int] = None,
    ) -> HazardReport:
        settings = get_settings()
        latest = await self.get_latest_verification_run(report.id)
        if latest and latest.status == "PROCESSING":
            raise ValidationException("Verification is already processing for this report.")

        previous_attempt = await self.session.execute(
            select(func.max(ReportVerificationRun.attempt)).where(
                ReportVerificationRun.report_id == report.id
            )
        )
        run = ReportVerificationRun(
            report_id=report.id,
            requested_by_user_id=requested_by_user_id,
            attempt=(previous_attempt.scalar_one_or_none() or 0) + 1,
            status="PROCESSING",
            created_at=utc_now_naive(),
        )
        report.status = ReportStatus.PROCESSING
        self.session.add(report)
        self.session.add(run)
        await self.session.commit()
        await self.session.refresh(run)

        try:
            media = await self.report_repo.get_media_by_report_id(report.id)
            possible_duplicates = await self._find_possible_duplicates(report)
            baseline = await self._calculate_baseline_evidence(
                report,
                media,
                possible_duplicates,
            )
            text = analyze_report_text(
                report.title,
                report.description,
                report.hazard_type,
                report.location_name,
            )
            geography = validate_geography(
                report.latitude,
                report.longitude,
                text["location_reference"],
            )
            temporal = validate_temporal(
                report.incident_datetime,
                utc_now_naive(),
                settings.REPORT_TEMPORAL_MAX_AGE_DAYS,
            )
            image_evidence = []
            for item in media:
                try:
                    image_result = json.loads(item.cv_labels) if item.cv_labels else {
                        "status": "NOT_ANALYZED",
                        "model_name": None,
                        "model_version": None,
                        "predicted_class": None,
                        "confidence": None,
                        "explanation": "No stored image analysis is available.",
                    }
                except json.JSONDecodeError:
                    image_result = {
                        "status": "INVALID_STORED_RESULT",
                        "explanation": "Stored image analysis could not be decoded.",
                    }
                image_evidence.append({
                    "media_id": item.id,
                    "media_type": item.media_type,
                    **image_result,
                })
            if not image_evidence:
                image_evidence.append(analyze_image(None))

            user = await self.user_repo.get_by_id(report.user_id)
            aggregation = aggregate_evidence(
                baseline,
                text,
                geography,
                temporal,
                possible_duplicates,
                reporter_trust_score=user.trust_score if user else 50.0,
            )
            result = {
                "pipeline_version": "phase3-v1",
                "processing_status": "COMPLETED",
                "evaluated_at": utc_now_naive().isoformat(),
                "baseline": baseline,
                "image_analysis": image_evidence,
                "duplicate_analysis": {
                    "status": "POSSIBLE_DUPLICATES" if possible_duplicates else "NO_MATCH_FOUND",
                    "matches": possible_duplicates,
                    "thresholds": {
                        "radius_km": settings.REPORT_DUPLICATE_RADIUS_KM,
                        "window_hours": settings.REPORT_DUPLICATE_WINDOW_HOURS,
                        "image_hash_distance": settings.REPORT_DUPLICATE_IMAGE_HASH_DISTANCE,
                        "text_similarity": settings.REPORT_DUPLICATE_TEXT_THRESHOLD,
                    },
                    "automatic_rejection": False,
                },
                "text_analysis": text,
                "geographic_validation": geography,
                "temporal_validation": temporal,
                "aggregation": aggregation,
                "score_label": (
                    "Heuristic evidence assessment; not a calibrated probability."
                ),
                "model_details": {
                    "rule_engine": "ReportVerifierAI",
                    "rule_version": "v1.2-multimodal",
                    "image_classifier": "not-configured",
                    "image_model_version": None,
                },
            }

            report.ai_confidence_score = baseline["confidence_score"]
            report.weather_validated = baseline["weather_supported"]
            report.status = ReportStatus.NEEDS_HUMAN_REVIEW
            saved_report = await self.report_repo.update(report)
            run.status = "COMPLETED"
            run.result_json = json.dumps(result, separators=(",", ":"))
            run.completed_at = utc_now_naive()
            self.session.add(run)
            await self.session.commit()
            return saved_report
        except Exception:
            logger.exception(
                "Multi-stage report verification failed for report_id=%s",
                report.id,
            )
            fallback_succeeded = False
            try:
                fallback = await self._calculate_baseline_evidence(report)
                report.ai_confidence_score = fallback["confidence_score"]
                report.weather_validated = fallback["weather_supported"]
                fallback_succeeded = True
            except Exception:
                logger.exception(
                    "Baseline report verification fallback failed for report_id=%s",
                    report.id,
                )

            report.status = ReportStatus.NEEDS_HUMAN_REVIEW
            saved_report = await self.report_repo.update(report)
            run.status = "FAILED"
            run.error_message = (
                "Multi-stage analysis failed; the report remains available for human review."
            )
            run.result_json = json.dumps({
                "pipeline_version": "phase3-v1",
                "processing_status": "FAILED",
                "recommendation": "HUMAN_REVIEW",
                "baseline_fallback_succeeded": fallback_succeeded,
            })
            run.completed_at = utc_now_naive()
            self.session.add(run)
            await self.session.commit()
            return saved_report

    async def _find_possible_duplicates(
        self,
        report: HazardReport,
    ) -> List[dict[str, Any]]:
        settings = get_settings()
        candidates = await self.report_repo.find_recent_in_area(
            report.latitude,
            report.longitude,
            radius_km=settings.REPORT_DUPLICATE_RADIUS_KM,
            hours=settings.REPORT_DUPLICATE_WINDOW_HOURS,
            hazard_type=report.hazard_type,
        )
        current_media = await self.report_repo.get_media_by_report_id(report.id)
        matches: dict[int, dict[str, Any]] = {}
        normalized_description = " ".join(report.description.casefold().split())

        for candidate in candidates:
            if candidate.id == report.id:
                continue
            existing_media = await self.report_repo.get_media_by_report_id(
                candidate.id
            )
            match_methods: list[str] = []
            matching_media_ids: list[int] = []
            max_image_similarity = 0.0
            minimum_hash_distance: Optional[int] = None

            for current_item in current_media:
                for existing_item in existing_media:
                    if (
                        current_item.file_hash
                        and current_item.file_hash == existing_item.file_hash
                    ):
                        match_methods.append("exact_file_hash")
                        matching_media_ids.append(current_item.id)
                        max_image_similarity = 1.0
                        minimum_hash_distance = 0
                        continue
                    if (
                        current_item.perceptual_hash
                        and existing_item.perceptual_hash
                    ):
                        distance = hamming_distance(
                            current_item.perceptual_hash,
                            existing_item.perceptual_hash,
                        )
                        if (
                            distance <= settings.REPORT_DUPLICATE_IMAGE_HASH_DISTANCE
                            and distance < (
                                minimum_hash_distance
                                if minimum_hash_distance is not None
                                else 65
                            )
                        ):
                            match_methods.append("perceptual_hash")
                            matching_media_ids.append(current_item.id)
                            minimum_hash_distance = distance
                            max_image_similarity = max(
                                max_image_similarity,
                                1.0 - distance / 64.0,
                            )

            candidate_description = " ".join(candidate.description.casefold().split())
            description_similarity = SequenceMatcher(
                None,
                normalized_description,
                candidate_description,
            ).ratio()
            if description_similarity >= settings.REPORT_DUPLICATE_TEXT_THRESHOLD:
                match_methods.append("description_similarity")

            if not match_methods:
                continue
            if candidate.id not in matches:
                matches[candidate.id] = {
                    "matched_report_id": candidate.id,
                    "distance_km": round(
                        haversine_distance_km(
                            report.latitude,
                            report.longitude,
                            candidate.latitude,
                            candidate.longitude,
                        ),
                        2,
                    ),
                    "time_difference_minutes": round(
                        abs(
                            (
                                ensure_utc(report.created_at)
                                - ensure_utc(candidate.created_at)
                            ).total_seconds()
                        )
                        / 60,
                        1,
                    ),
                    "description_similarity": round(description_similarity, 3),
                    "image_similarity": round(max_image_similarity, 3),
                    "similarity": round(
                        max(description_similarity, max_image_similarity),
                        3,
                    ),
                    "image_hash_distance": minimum_hash_distance,
                    "matching_media_ids": [],
                    "match_methods": [],
                }
            match = matches[candidate.id]
            match["matching_media_ids"] = sorted(set(
                match["matching_media_ids"] + matching_media_ids
            ))
            match["match_methods"] = sorted(set(
                match["match_methods"] + match_methods
            ))
            match["image_similarity"] = max(
                match["image_similarity"],
                round(max_image_similarity, 3),
            )
            match["similarity"] = max(
                match["similarity"],
                round(max(description_similarity, max_image_similarity), 3),
            )
            if minimum_hash_distance is not None:
                previous = match["image_hash_distance"]
                match["image_hash_distance"] = (
                    minimum_hash_distance
                    if previous is None
                    else min(previous, minimum_hash_distance)
                )

        return list(matches.values())

    # ========================================================
    # RULE-BASED FALLBACK
    # ========================================================

    async def run_baseline_verification(
        self,
        report: HazardReport,
    ) -> HazardReport:
        """Run the existing rules as fallback and always leave decisions to a human."""
        media = await self.report_repo.get_media_by_report_id(report.id)
        baseline = await self._calculate_baseline_evidence(report, media)
        report.ai_confidence_score = baseline["confidence_score"]
        report.weather_validated = baseline["weather_supported"]
        report.status = ReportStatus.NEEDS_HUMAN_REVIEW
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
        reviewer_view: bool = False,
    ) -> dict:
        """Retrieve a report and its associated media."""

        report = await self.get_report(report_id)

        media = await self.report_repo.get_media_by_report_id(
            report_id
        )
        latest_run = await self.get_latest_verification_run(report_id)
        verification_result = None
        if latest_run and latest_run.result_json:
            try:
                verification_result = json.loads(latest_run.result_json)
            except json.JSONDecodeError:
                logger.error(
                    "Stored verification result is invalid for report_id=%s",
                    report_id,
                )
                verification_result = {
                    "processing_status": "INVALID_STORED_RESULT",
                    "recommendation": "HUMAN_REVIEW",
                }
        if verification_result is not None and not reviewer_view:
            aggregation = verification_result.get("aggregation", {})
            verification_result = {
                "processing_status": verification_result.get("processing_status"),
                "assessment_score": aggregation.get("assessment_score"),
                "assessment_category": aggregation.get("assessment_category"),
                "recommendation": aggregation.get(
                    "recommendation",
                    verification_result.get("recommendation"),
                ),
                "score_label": verification_result.get("score_label"),
            }

        return {
            "id": report.id,
            "report_number": report.report_number,
            "user_id": report.user_id,
            "title": report.title,
            "hazard_type": report.hazard_type,
            "severity": report.severity,
            "description": report.description,
            "latitude": report.latitude,
            "longitude": report.longitude,
            "location_name": report.location_name,
            "location_accuracy": report.location_accuracy,
            "incident_datetime": report.incident_datetime,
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
            "verification_processing_status": (
                latest_run.status if latest_run else None
            ),
            "verification_result": verification_result,
        }

    async def get_latest_verification_run(
        self,
        report_id: int,
    ) -> Optional[ReportVerificationRun]:
        statement = (
            select(ReportVerificationRun)
            .where(ReportVerificationRun.report_id == report_id)
            .order_by(
                desc(ReportVerificationRun.created_at),
                desc(ReportVerificationRun.id),
            )
            .limit(1)
        )
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def get_verification_history(
        self,
        report_id: int,
    ) -> List[dict[str, Any]]:
        statement = (
            select(ReportVerificationRun)
            .where(ReportVerificationRun.report_id == report_id)
            .order_by(
                desc(ReportVerificationRun.created_at),
                desc(ReportVerificationRun.id),
            )
        )
        result = await self.session.execute(statement)
        history = []
        for run in result.scalars().all():
            try:
                run_result = json.loads(run.result_json) if run.result_json else None
            except json.JSONDecodeError:
                logger.error(
                    "Stored verification result is invalid for run_id=%s",
                    run.id,
                )
                run_result = None
            history.append({
                "id": run.id,
                "report_id": run.report_id,
                "requested_by_user_id": run.requested_by_user_id,
                "attempt": run.attempt,
                "status": run.status,
                "model_name": run.model_name,
                "model_version": run.model_version,
                "result": run_result,
                "error_message": run.error_message,
                "created_at": run.created_at,
                "completed_at": run.completed_at,
            })
        return history

    async def get_reports_for_review(
        self,
        skip: int = 0,
        limit: int = 50,
    ) -> List[dict]:
        reports = await self.report_repo.list_reports_for_review(
            skip=skip,
            limit=limit,
        )
        return [
            await self.get_report_with_media(report.id, reviewer_view=True)
            for report in reports
        ]

    async def retry_verification(
        self,
        report_id: int,
        requested_by_user_id: int,
    ) -> HazardReport:
        settings = get_settings()
        report = await self.get_report(report_id)
        if report.status in {
            ReportStatus.VERIFIED,
            ReportStatus.REJECTED,
            ReportStatus.RESOLVED,
            ReportStatus.CANCELLED,
        }:
            raise ValidationException(
                "Finalized reports cannot be reprocessed."
            )
        history = await self.get_verification_history(report_id)
        failed_runs = sum(run["status"] == "FAILED" for run in history)
        latest_run = await self.get_latest_verification_run(report_id)
        if latest_run and latest_run.status == "PROCESSING":
            raise ValidationException("Verification is already processing for this report.")
        if failed_runs >= settings.REPORT_VERIFICATION_MAX_RETRIES:
            raise ValidationException(
                "The verification retry limit has been reached."
            )
        return await self.run_multistage_verification(
            report,
            requested_by_user_id=requested_by_user_id,
        )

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

        user_reports = await self.report_repo.list_user_reports(
            user_id,
            skip=skip,
            limit=limit,
        )
        return [
            await self.get_report_with_media(report.id)
            for report in user_reports
        ]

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
        previous_status = report.status.value

        allowed_target_statuses = {
            ReportStatus.UNDER_REVIEW,
            ReportStatus.VERIFIED,
            ReportStatus.REJECTED,
            ReportStatus.NEEDS_HUMAN_REVIEW,
        }
        if update.status not in allowed_target_statuses:
            raise ValidationException("Invalid report verification status.")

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

        updated = await self.report_repo.update(report)
        self.session.add(AuditLog(
            actor_user_id=moderator_user_id,
            action=f"REPORT_{update.status.value}",
            target_entity="HazardReport",
            entity_id=str(report.id),
            previous_state_json=previous_status,
            new_state_json=update.status.value,
        ))
        await self.session.commit()
        return updated