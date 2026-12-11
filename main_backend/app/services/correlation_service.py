from datetime import datetime, timedelta, timezone
from math import isfinite
from typing import Optional, Sequence, Tuple

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.hazard_event import HazardEvent
from app.models.event_source import EventSource
from app.models.hazard_report import HazardReport
from app.models.social_media import SocialMediaPost

from app.repositories.hazard_event_repository import (
    HazardEventRepository,
)
from app.repositories.event_source_repository import (
    EventSourceRepository,
)

from app.utils.geo import haversine_distance_km
from app.utils.time import utc_now


class CorrelationService:
    """
    Correlate citizen reports and social-media posts into candidate
    hazard events.

    Correlation groups evidence; it does not prove an event is genuine.

    confidence_score is an evidence-support score, not a calibrated
    probability that a hazard is real.

    EventSource does not currently track author identity or repost
    lineage, so multiple posts of the same source category do not
    automatically increase confidence.
    """

    MATCH_RADIUS_KM = 10.0
    MATCH_TIME_WINDOW_HOURS = 6

    SOURCE_TYPE_BONUS = 0.05
    MAX_SOURCE_TYPE_BONUS = 0.10

    def __init__(self, session: AsyncSession):
        self.event_repo = HazardEventRepository(session)
        self.source_repo = EventSourceRepository(session)

    # ============================================================
    # NORMALIZATION HELPERS
    # ============================================================

    @staticmethod
    def _normalize_datetime(
        value: Optional[datetime],
    ) -> Optional[datetime]:
        """Normalize a datetime to timezone-aware UTC."""
        if value is None:
            return None

        if value.tzinfo is None or value.utcoffset() is None:
            return value.replace(tzinfo=timezone.utc)

        return value.astimezone(timezone.utc)

    @staticmethod
    def _normalize_confidence(
        confidence: Optional[float],
    ) -> float:
        """
        Normalize confidence to the range 0..1.

        Values greater than 1 are interpreted as percentages.
        Invalid, missing, and non-finite values become 0.
        """
        if confidence is None:
            return 0.0

        try:
            value = float(confidence)
        except (TypeError, ValueError):
            return 0.0

        if not isfinite(value):
            return 0.0

        if value > 1.0:
            value /= 100.0

        return max(0.0, min(1.0, value))

    @classmethod
    def _normalize_report_confidence(
        cls,
        confidence: Optional[float],
    ) -> float:
        return cls._normalize_confidence(confidence)

    @classmethod
    def _normalize_source_confidence(
        cls,
        confidence: Optional[float],
    ) -> float:
        return cls._normalize_confidence(confidence)

    @staticmethod
    def _validate_coordinates(
        latitude: float,
        longitude: float,
    ) -> None:
        """Reject missing, non-finite, or out-of-range coordinates."""
        try:
            lat = float(latitude)
            lon = float(longitude)
        except (TypeError, ValueError):
            raise ValueError("Latitude and longitude must be numeric.")

        if not isfinite(lat) or not -90.0 <= lat <= 90.0:
            raise ValueError("Latitude must be between -90 and 90.")

        if not isfinite(lon) or not -180.0 <= lon <= 180.0:
            raise ValueError("Longitude must be between -180 and 180.")

    @staticmethod
    def _hazard_value(hazard_type) -> str:
        """Get the value from a string or enum-like hazard type."""
        value = getattr(hazard_type, "value", hazard_type)
        return str(value)

    @classmethod
    def _hazard_title(cls, hazard_type) -> str:
        return cls._hazard_value(hazard_type).replace(
            "_", " "
        ).title()

    @staticmethod
    def _database_datetime(
        value: Optional[datetime],
    ) -> Optional[datetime]:
        """Return UTC as a naive datetime for timestamp-without-time-zone columns."""
        normalized = CorrelationService._normalize_datetime(value)
        return normalized.replace(tzinfo=None) if normalized is not None else None

    # ============================================================
    # CITIZEN REPORT CORRELATION
    # ============================================================

    async def correlate_hazard_report(
        self,
        report: HazardReport,
    ) -> HazardEvent:
        """Match a citizen report to an event or create a new event."""
        if report.id is None:
            raise ValueError(
                "The hazard report must be saved before correlation."
            )

        self._validate_coordinates(
            report.latitude,
            report.longitude,
        )

        observed_at = self._normalize_datetime(
            getattr(report, "observed_at", None)
            or report.created_at
            or utc_now()
        )

        if observed_at is None:
            observed_at = self._normalize_datetime(utc_now())

        query_time = self._normalize_datetime(observed_at)

        candidates = await self.event_repo.find_nearby_events(
            hazard_type=report.hazard_type,
            latitude=float(report.latitude),
            longitude=float(report.longitude),
            time_from=query_time - timedelta(
                hours=self.MATCH_TIME_WINDOW_HOURS
            ),
            time_to=query_time + timedelta(
                hours=self.MATCH_TIME_WINDOW_HOURS
            ),
        )

        matched_event = self._find_matching_event(
            candidates=candidates,
            latitude=float(report.latitude),
            longitude=float(report.longitude),
            timestamp=observed_at,
        )

        ai_confidence = self._normalize_report_confidence(
            getattr(report, "ai_confidence_score", 0.0)
        )

        crowd_confidence = self._normalize_report_confidence(
            getattr(report, "crowd_confidence_score", 0.0)
        )

        report_confidence = (
            ai_confidence
            if ai_confidence > 0
            else crowd_confidence
        )

        description = (
            getattr(report, "description", None) or ""
        ).strip()

        evidence_note = (
            f"Citizen report #{report.id}: {description}"
        ).strip()

        if matched_event is not None:
            return await self._persist_correlation(
                event=matched_event,
                source_type="HAZARD_REPORT",
                source_id=report.id,
                source_confidence=report_confidence,
                evidence_note=evidence_note,
            )

        event = self._create_event_from_report(
            report=report,
            report_confidence=report_confidence,
            observed_at=observed_at,
        )

        return await self._persist_correlation(
            event=event,
            source_type="HAZARD_REPORT",
            source_id=report.id,
            source_confidence=report_confidence,
            evidence_note=evidence_note,
            create_event=True,
        )

    # ============================================================
    # SOCIAL-MEDIA CORRELATION
    # ============================================================

    async def correlate_social_post(
        self,
        post: SocialMediaPost,
    ) -> HazardEvent:
        """Match a classified, geolocated social post to an event."""
        if post.id is None:
            raise ValueError(
                "The social-media post must be saved before correlation."
            )

        if post.detected_hazard is None:
            raise ValueError(
                "Social media post must have a detected hazard type."
            )

        if post.latitude is None or post.longitude is None:
            raise ValueError(
                "Social media post must have coordinates for correlation."
            )

        self._validate_coordinates(
            post.latitude,
            post.longitude,
        )

        observed_at = self._normalize_datetime(
            post.post_timestamp
            or post.created_at
            or utc_now()
        )

        if observed_at is None:
            observed_at = self._normalize_datetime(utc_now())

        query_time = self._normalize_datetime(observed_at)

        candidates = await self.event_repo.find_nearby_events(
            hazard_type=post.detected_hazard,
            latitude=float(post.latitude),
            longitude=float(post.longitude),
            time_from=query_time - timedelta(
                hours=self.MATCH_TIME_WINDOW_HOURS
            ),
            time_to=query_time + timedelta(
                hours=self.MATCH_TIME_WINDOW_HOURS
            ),
        )

        matched_event = self._find_matching_event(
            candidates=candidates,
            latitude=float(post.latitude),
            longitude=float(post.longitude),
            timestamp=observed_at,
        )

        social_confidence = self._normalize_source_confidence(
            post.relevance_score
        )

        evidence_note = (
            f"Public {post.platform} post #{post.id}; "
            f"rule-based hazard relevance score "
            f"{social_confidence:.3f}. Human review required."
        )

        if matched_event is not None:
            return await self._persist_correlation(
                event=matched_event,
                source_type="SOCIAL_MEDIA",
                source_id=post.id,
                source_confidence=social_confidence,
                evidence_note=evidence_note,
            )

        event = self._create_event_from_social_post(
            post=post,
            social_confidence=social_confidence,
            observed_at=observed_at,
        )

        return await self._persist_correlation(
            event=event,
            source_type="SOCIAL_MEDIA",
            source_id=post.id,
            source_confidence=social_confidence,
            evidence_note=evidence_note,
            create_event=True,
        )

    # ============================================================
    # PERSIST CORRELATION
    # ============================================================

    async def _persist_correlation(
        self,
        event: HazardEvent,
        source_type: str,
        source_id: int,
        source_confidence: float,
        evidence_note: Optional[str],
        create_event: bool = False,
    ) -> HazardEvent:
        """Commit an event and its evidence summary as one transaction."""
        event_id = event.id

        try:
            if create_event:
                await self.event_repo.create_event(event)

            event_id = event.id

            await self._attach_source(
                event=event,
                source_type=source_type,
                source_id=source_id,
                source_confidence=source_confidence,
                evidence_note=evidence_note,
            )

            await self.event_repo.session.commit()

        except IntegrityError as exc:
            await self.event_repo.session.rollback()

            if (
                self._is_duplicate_source_conflict(exc)
                and event_id is not None
            ):
                existing_source = await self.source_repo.get_source(
                    event_id=event_id,
                    source_type=source_type,
                    source_id=source_id,
                )

                if existing_source is not None:
                    existing_event = await self.event_repo.get_event(
                        event_id
                    )

                    if existing_event is not None:
                        return existing_event

            raise

        except Exception:
            await self.event_repo.session.rollback()
            raise

        return event

    @staticmethod
    def _is_duplicate_source_conflict(
        error: IntegrityError,
    ) -> bool:
        """Identify only the event-source identity uniqueness violation."""
        constraint_name = getattr(
            getattr(error.orig, "diag", None),
            "constraint_name",
            None,
        )

        if constraint_name == "uq_event_source_identity":
            return True

        return (
            "UNIQUE constraint failed: event_sources.event_id, "
            "event_sources.source_type, event_sources.source_id"
        ) in str(error.orig)

    # ============================================================
    # EVENT MATCHING
    # ============================================================

    def _find_matching_event(
        self,
        candidates: Sequence[HazardEvent],
        latitude: float,
        longitude: float,
        timestamp: datetime,
    ) -> Optional[HazardEvent]:
        """
        Select the best event within the geographic and time thresholds.

        Distance is the primary criterion; time difference breaks ties.
        """
        self._validate_coordinates(latitude, longitude)

        source_time = self._normalize_datetime(timestamp)

        if source_time is None:
            return None

        eligible: list[
            Tuple[float, float, int, HazardEvent]
        ] = []

        max_delta = timedelta(
            hours=self.MATCH_TIME_WINDOW_HOURS
        )

        for event in candidates:
            if event.latitude is None or event.longitude is None:
                continue

            try:
                event_latitude = float(event.latitude)
                event_longitude = float(event.longitude)

                if (
                    not isfinite(event_latitude)
                    or not isfinite(event_longitude)
                    or not -90 <= event_latitude <= 90
                    or not -180 <= event_longitude <= 180
                ):
                    continue

                distance_km = haversine_distance_km(
                    float(latitude),
                    float(longitude),
                    event_latitude,
                    event_longitude,
                )

            except (TypeError, ValueError):
                continue

            if not isfinite(distance_km):
                continue

            if distance_km > self.MATCH_RADIUS_KM:
                continue

            event_times = [
                self._normalize_datetime(
                    getattr(event, "start_time", None)
                ),
                self._normalize_datetime(
                    getattr(event, "last_updated", None)
                ),
            ]

            event_times = [
                value for value in event_times
                if value is not None
            ]

            if not event_times:
                continue

            time_delta = min(
                abs(source_time - event_time)
                for event_time in event_times
            )

            if time_delta > max_delta:
                continue

            eligible.append(
                (
                    distance_km,
                    time_delta.total_seconds(),
                    event.id or 0,
                    event,
                )
            )

        if not eligible:
            return None

        eligible.sort(
            key=lambda item: (
                item[0],
                item[1],
                item[2],
            )
        )

        return eligible[0][3]

    # ============================================================
    # EVIDENCE SOURCE ATTACHMENT
    # ============================================================

    async def _attach_source(
        self,
        event: HazardEvent,
        source_type: str,
        source_id: Optional[int],
        source_confidence: float,
        evidence_note: Optional[str] = None,
    ) -> EventSource:
        """Attach evidence once and refresh event summary fields."""
        if event.id is None:
            raise ValueError(
                "Event must be saved before attaching evidence."
            )

        if source_id is None:
            raise ValueError(
                "source_id is required when attaching an event source."
            )

        existing_source = await self.source_repo.get_source(
            event_id=event.id,
            source_type=source_type,
            source_id=source_id,
        )

        saved_source = existing_source

        if saved_source is None:
            source = EventSource(
                event_id=event.id,
                source_type=source_type,
                source_id=source_id,
                confidence_score=self._normalize_source_confidence(
                    source_confidence
                ),
                evidence_note=evidence_note,
            )

            saved_source = await self.source_repo.add_source(source)

        sources = await self.source_repo.get_event_sources(event.id)

        event.source_count = len(sources)
        event.confidence_score = self._calculate_event_confidence(
            sources
        )
        event.last_updated = self._database_datetime(utc_now())

        await self.event_repo.update_event(event)

        return saved_source

    # ============================================================
    # EVENT CONFIDENCE
    # ============================================================

    def _calculate_event_confidence(
        self,
        sources: Sequence[EventSource],
    ) -> float:
        """
        Calculate a conservative evidence-support score from 0 to 1.

        Uses the strongest source score as the baseline. Repeated sources
        of the same category do not automatically increase the score.
        A small bonus is awarded for additional distinct source categories.

        This score is not a calibrated probability of truth.
        """
        if not sources:
            return 0.0

        confidences = [
            self._normalize_source_confidence(
                source.confidence_score
            )
            for source in sources
        ]

        strongest_signal = max(confidences)

        source_types = {
            str(
                getattr(source.source_type, "value", source.source_type)
            ).strip().upper()
            for source in sources
            if source.source_type
        }

        additional_types = max(
            0,
            len(source_types) - 1,
        )

        diversity_bonus = min(
            self.MAX_SOURCE_TYPE_BONUS,
            additional_types * self.SOURCE_TYPE_BONUS,
        )

        return round(
            min(1.0, strongest_signal + diversity_bonus),
            3,
        )

    # ============================================================
    # CREATE EVENT FROM CITIZEN REPORT
    # ============================================================

    def _create_event_from_report(
        self,
        report: HazardReport,
        report_confidence: Optional[float] = None,
        observed_at: Optional[datetime] = None,
    ) -> HazardEvent:
        """Construct a new hazard event from a citizen report."""
        if report_confidence is None:
            ai_confidence = self._normalize_report_confidence(
                getattr(report, "ai_confidence_score", 0.0)
            )

            crowd_confidence = self._normalize_report_confidence(
                getattr(report, "crowd_confidence_score", 0.0)
            )

            report_confidence = (
                ai_confidence
                if ai_confidence > 0
                else crowd_confidence
            )

        occurrence_time = self._database_datetime(
            observed_at or report.created_at or utc_now()
        )

        return HazardEvent(
            hazard_type=report.hazard_type,
            severity=report.severity,
            latitude=report.latitude,
            longitude=report.longitude,
            location_name=report.location_name,
            confidence_score=self._normalize_report_confidence(
                report_confidence
            ),
            source_count=0,
            title=f"{self._hazard_title(report.hazard_type)} detected",
            description=report.description,
            status="DETECTED",
            start_time=occurrence_time,
            last_updated=self._database_datetime(utc_now()),
        )

    # ============================================================
    # CREATE EVENT FROM SOCIAL-MEDIA POST
    # ============================================================

    def _create_event_from_social_post(
        self,
        post: SocialMediaPost,
        social_confidence: Optional[float] = None,
        observed_at: Optional[datetime] = None,
    ) -> HazardEvent:
        """Construct a new hazard event from a social-media post."""
        if post.detected_hazard is None:
            raise ValueError(
                "Social media post must have a detected hazard type."
            )

        if post.latitude is None or post.longitude is None:
            raise ValueError(
                "Social media post must have coordinates."
            )

        if social_confidence is None:
            social_confidence = self._normalize_source_confidence(
                post.relevance_score
            )

        occurrence_time = self._database_datetime(
            observed_at
            or post.post_timestamp
            or post.created_at
            or utc_now()
        )

        return HazardEvent(
            hazard_type=post.detected_hazard,
            severity=post.severity,
            latitude=post.latitude,
            longitude=post.longitude,
            location_name=post.extracted_location,
            confidence_score=self._normalize_source_confidence(
                social_confidence
            ),
            source_count=0,
            title=(
                f"Potential {self._hazard_title(post.detected_hazard)} "
                "social signal"
            ),
            description=(
                "Potential hazard signal from a public social-media post; "
                "human verification required."
            ),
            status="DETECTED",
            start_time=occurrence_time,
            last_updated=self._database_datetime(utc_now()),
        )