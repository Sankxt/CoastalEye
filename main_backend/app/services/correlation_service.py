from datetime import datetime, timedelta
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.hazard_event import HazardEvent
from app.models.event_source import EventSource
from app.models.hazard_report import HazardReport
from app.models.social_media import SocialMediaPost

from app.repositories.hazard_event_repository import HazardEventRepository
from app.repositories.event_source_repository import EventSourceRepository
from app.utils.geo import haversine_distance_km
from app.utils.time import utc_now


class CorrelationService:
    """
    Correlates crowdsourced hazard evidence into real-world hazard events.

    Sources currently supported:
    - HazardReport
    - SocialMediaPost
    """

    MATCH_RADIUS_KM = 10.0
    MATCH_TIME_WINDOW_HOURS = 6

    def __init__(self, session: AsyncSession):
        self.event_repo = HazardEventRepository(session)
        self.source_repo = EventSourceRepository(session)

    # ============================================================
    # CONFIDENCE NORMALIZATION
    # ============================================================

    def _normalize_report_confidence(
        self,
        confidence: float,
    ) -> float:
        """
        Normalize report confidence to the 0.0-1.0 range.

        Report confidence may be stored as:
        - 0.0-1.0
        - 0-100

        Tests or other callers may provide an already-normalized
        0-1 value.
        """

        if confidence <= 1.0:
            return max(0.0, confidence)

        return min(1.0, confidence / 100.0)

    def _normalize_source_confidence(
        self,
        confidence: float,
    ) -> float:
        """
        Keep every evidence-source confidence inside 0.0-1.0.
        """

        return max(
            0.0,
            min(1.0, confidence),
        )

    # ============================================================
    # HAZARD REPORT CORRELATION
    # ============================================================

    async def correlate_hazard_report(
        self,
        report: HazardReport,
    ) -> HazardEvent:

        candidates = await self.event_repo.find_nearby_events(
            hazard_type=report.hazard_type,
            latitude=report.latitude,
            longitude=report.longitude,
            time_from=utc_now()
            - timedelta(hours=self.MATCH_TIME_WINDOW_HOURS),
            time_to=utc_now(),
        )

        matched_event = self._find_matching_event(
            candidates=candidates,
            latitude=report.latitude,
            longitude=report.longitude,
            timestamp=report.created_at,
        )

        # --------------------------------------------------------
        # CONFIDENCE SOURCE
        # --------------------------------------------------------
        #
        # AI verification confidence is the primary confidence
        # signal for a hazard report.
        #
        # Crowd confidence remains as a fallback when AI
        # confidence is unavailable or zero.
        # --------------------------------------------------------

        ai_confidence = getattr(
            report,
            "ai_confidence_score",
            0.0,
        )

        if ai_confidence > 0:
            report_confidence = self._normalize_report_confidence(
                ai_confidence
            )
        else:
            report_confidence = self._normalize_report_confidence(
                report.crowd_confidence_score
            )

        evidence_note = (
            f"Report #{report.id}: {report.description}"
        )

        # --------------------------------------------------------
        # Existing event found
        # --------------------------------------------------------

        if matched_event:

            await self._attach_source(
                event=matched_event,
                source_type="HAZARD_REPORT",
                source_id=report.id,
                source_confidence=report_confidence,
                evidence_note=evidence_note,
            )

            return matched_event

        # --------------------------------------------------------
        # No matching event -> create new event
        # --------------------------------------------------------

        event = self._create_event_from_report(report)

        event = await self.event_repo.create_event(event)

        await self._attach_source(
            event=event,
            source_type="HAZARD_REPORT",
            source_id=report.id,
            source_confidence=report_confidence,
            evidence_note=evidence_note,
        )

        return event

    # ============================================================
    # SOCIAL MEDIA CORRELATION
    # ============================================================

    async def correlate_social_post(
        self,
        post: SocialMediaPost,
    ) -> HazardEvent:

        if (
            post.detected_hazard is None
            or post.latitude is None
            or post.longitude is None
        ):
            raise ValueError(
                "Social media post must have hazard type and "
                "coordinates for correlation."
            )

        timestamp = (
            post.post_timestamp or post.created_at
        )

        candidates = await self.event_repo.find_nearby_events(
            hazard_type=post.detected_hazard,
            latitude=post.latitude,
            longitude=post.longitude,
            time_from=utc_now()
            - timedelta(hours=self.MATCH_TIME_WINDOW_HOURS),
            time_to=utc_now(),
        )

        matched_event = self._find_matching_event(
            candidates=candidates,
            latitude=post.latitude,
            longitude=post.longitude,
            timestamp=timestamp,
        )

        social_confidence = (
            self._normalize_source_confidence(
                post.urgency_score
            )
        )

        evidence_note = (
            f"Social post #{post.id}: {post.content}"
        )

        # --------------------------------------------------------
        # Existing event found
        # --------------------------------------------------------

        if matched_event:

            await self._attach_source(
                event=matched_event,
                source_type="SOCIAL_MEDIA",
                source_id=post.id,
                source_confidence=social_confidence,
                evidence_note=evidence_note,
            )

            return matched_event

        # --------------------------------------------------------
        # No matching event -> create new event
        # --------------------------------------------------------

        event = self._create_event_from_social_post(
            post
        )

        event = await self.event_repo.create_event(
            event
        )

        await self._attach_source(
            event=event,
            source_type="SOCIAL_MEDIA",
            source_id=post.id,
            source_confidence=social_confidence,
            evidence_note=evidence_note,
        )

        return event

    # ============================================================
    # EVENT MATCHING
    # ============================================================

    def _find_matching_event(
        self,
        candidates: list[HazardEvent],
        latitude: float,
        longitude: float,
        timestamp: datetime,
    ) -> Optional[HazardEvent]:

        for event in candidates:

            # ----------------------------------------------------
            # Geographic matching
            # ----------------------------------------------------

            distance = haversine_distance_km(
                latitude,
                longitude,
                event.latitude,
                event.longitude,
            )

            if distance > self.MATCH_RADIUS_KM:
                continue

            # ----------------------------------------------------
            # Time matching
            # ----------------------------------------------------

            time_difference = abs(
                timestamp - event.last_updated
            )

            if (
                time_difference
                > timedelta(
                    hours=self.MATCH_TIME_WINDOW_HOURS
                )
            ):
                continue

            # Both location and time are close enough.
            return event

        return None

    # ============================================================
    # ATTACH EVIDENCE SOURCE
    # ============================================================

    async def _attach_source(
        self,
        event: HazardEvent,
        source_type: str,
        source_id: Optional[int],
        source_confidence: float,
        evidence_note: Optional[str] = None,
    ) -> EventSource:

        if source_id is None:
            raise ValueError(
                "source_id is required when attaching an event source."
            )

        # --------------------------------------------------------
        # DUPLICATE SOURCE PROTECTION
        # --------------------------------------------------------

        existing_source = await self.source_repo.get_source(
            event_id=event.id,
            source_type=source_type,
            source_id=source_id,
        )

        if existing_source:
            return existing_source

        # --------------------------------------------------------
        # Create new evidence source
        # --------------------------------------------------------

        source = EventSource(
            event_id=event.id,
            source_type=source_type,
            source_id=source_id,
            confidence_score=(
                self._normalize_source_confidence(
                    source_confidence
                )
            ),
            evidence_note=evidence_note,
        )

        saved_source = await self.source_repo.add_source(
            source
        )

        # --------------------------------------------------------
        # Recalculate event statistics
        # --------------------------------------------------------

        sources = await self.source_repo.get_event_sources(
            event.id
        )

        event.source_count = len(sources)

        event.confidence_score = (
            self._calculate_event_confidence(
                sources
            )
        )

        event.last_updated = utc_now()

        await self.event_repo.update_event(event)

        return saved_source

    # ============================================================
    # EVENT CONFIDENCE
    # ============================================================

    def _calculate_event_confidence(
        self,
        sources: list[EventSource],
    ) -> float:

        if not sources:
            return 0.0

        # --------------------------------------------------------
        # Normalize source confidence values
        # --------------------------------------------------------

        confidences = [
            self._normalize_source_confidence(
                source.confidence_score
            )
            for source in sources
        ]

        # --------------------------------------------------------
        # Strongest evidence
        # --------------------------------------------------------

        strongest_signal = max(confidences)

        # --------------------------------------------------------
        # Corroboration bonus
        #
        # Every additional source provides +10%.
        # Maximum corroboration bonus = 20%.
        # --------------------------------------------------------

        corroboration_bonus = min(
            0.20,
            (len(sources) - 1) * 0.10,
        )

        # --------------------------------------------------------
        # Source diversity bonus
        #
        # Independent source types are stronger evidence.
        #
        # Example:
        # HAZARD_REPORT + SOCIAL_MEDIA
        # gets an additional 5%.
        # --------------------------------------------------------

        source_types = {
            source.source_type
            for source in sources
        }

        diversity_bonus = min(
            0.10,
            max(
                0,
                len(source_types) - 1,
            )
            * 0.05,
        )

        # --------------------------------------------------------
        # Final confidence
        # --------------------------------------------------------

        confidence = (
            strongest_signal
            + corroboration_bonus
            + diversity_bonus
        )

        return round(
            min(1.0, confidence),
            3,
        )

    # ============================================================
    # CREATE EVENT FROM HAZARD REPORT
    # ============================================================

    def _create_event_from_report(
        self,
        report: HazardReport,
    ) -> HazardEvent:

        # --------------------------------------------------------
        # Use AI confidence as the primary confidence signal.
        #
        # Fall back to crowd confidence if AI confidence
        # is unavailable or zero.
        # --------------------------------------------------------

        ai_confidence = getattr(
            report,
            "ai_confidence_score",
            0.0,
        )

        if ai_confidence > 0:
            report_confidence = (
                self._normalize_report_confidence(
                    ai_confidence
                )
            )
        else:
            report_confidence = (
                self._normalize_report_confidence(
                    report.crowd_confidence_score
                )
            )

        return HazardEvent(
            hazard_type=report.hazard_type,
            severity=report.severity,
            latitude=report.latitude,
            longitude=report.longitude,
            location_name=report.location_name,
            confidence_score=report_confidence,
            source_count=0,
            title=(
                f"{report.hazard_type.value.replace('_', ' ').title()} "
                f"detected"
            ),
            description=report.description,
            status="DETECTED",
            start_time=report.created_at,
            last_updated=utc_now(),
        )

    # ============================================================
    # CREATE EVENT FROM SOCIAL MEDIA
    # ============================================================

    def _create_event_from_social_post(
        self,
        post: SocialMediaPost,
    ) -> HazardEvent:

        social_confidence = (
            self._normalize_source_confidence(
                post.urgency_score
            )
        )

        return HazardEvent(
            hazard_type=post.detected_hazard,
            severity=post.severity,
            latitude=post.latitude,
            longitude=post.longitude,
            location_name=post.extracted_location,
            confidence_score=social_confidence,
            source_count=0,
            title=(
                f"{post.detected_hazard.value.replace('_', ' ').title()} "
                f"detected"
            ),
            description=post.content,
            status="DETECTED",
            start_time=(
                post.post_timestamp
                or post.created_at
            ),
            last_updated=utc_now(),
        )