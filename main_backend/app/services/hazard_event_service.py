
from typing import Any, Dict, List, Optional

from sqlalchemy.ext.asyncio import AsyncSession
from app.core.config import get_settings
from app.models.hazard_event import HazardEvent
from app.repositories.hazard_event_repository import HazardEventRepository
from app.repositories.event_source_repository import EventSourceRepository
from app.repositories.report_repository import ReportRepository
from app.repositories.monitoring_location_repository import MonitoringLocationRepository


ALLOWED_EVENT_STATUSES = {
    "DETECTED",
    "UNDER_REVIEW",
    "VERIFIED",
    "REJECTED",
}

HAZARD_REPORT_SOURCE = "HAZARD_REPORT"


class HazardEventService:
    """
    Service for viewing and moderating correlated hazard events.
    """

    def __init__(self, session: AsyncSession):
        self.event_repo = HazardEventRepository(session)
        self.source_repo = EventSourceRepository(session)
        self.report_repo = ReportRepository(session)
        self.location_repo = MonitoringLocationRepository(session)

    # ============================================================
    # INTERNAL HELPERS
    # ============================================================

    async def _get_existing_event(self, event_id: int) -> HazardEvent:
        """
        Retrieve an event or raise an error if it does not exist.
        """
        if event_id <= 0:
            raise ValueError("event_id must be a positive integer")

        event = await self.event_repo.get_event(event_id)

        if event is None:
            raise ValueError("Hazard event not found")

        return event

    # ============================================================
    # LIST HAZARD EVENTS
    # ============================================================

    async def list_events(
        self,
        limit: int = 50,
    ) -> List[HazardEvent]:
        """
        Return recent correlated hazard events.
        """
        safe_limit = max(1, min(limit, 100))

        return await self.event_repo.get_recent_events(
            limit=safe_limit
        )

    async def list_nearby_verified_events(
        self,
        user_id: int,
    ) -> List[HazardEvent]:
        location = await self.location_repo.get_for_user(user_id)
        if location is None:
            return []

        return await self.event_repo.get_verified_events_nearby(
            location.latitude,
            location.longitude,
            get_settings().COASTAL_ALERT_RADIUS_KM,
        )

    # ============================================================
    # GET SINGLE HAZARD EVENT
    # ============================================================

    async def get_event(
        self,
        event_id: int,
    ) -> HazardEvent:
        """
        Return one hazard event.
        """
        return await self._get_existing_event(event_id)

    # ============================================================
    # GET EVENT SOURCES
    # ============================================================

    async def get_event_sources(
        self,
        event_id: int,
    ) -> List[Dict[str, Any]]:
        """
        Return evidence sources attached to a hazard event.

        For HAZARD_REPORT sources, load media associated with
        the corresponding citizen report. Other source types
        receive an empty media list.
        """
        await self._get_existing_event(event_id)

        sources = await self.source_repo.get_event_sources(event_id)

        enriched_sources: List[Dict[str, Any]] = []

        for source in sources:
            media: List[Dict[str, Any]] = []

            source_type = source.source_type

            # Handle string-valued source types and enum-like values.
            if hasattr(source_type, "value"):
                source_type = source_type.value

            if source_type == HAZARD_REPORT_SOURCE:
                report_media = (
                    await self.report_repo.get_media_by_report_id(
                        source.source_id
                    )
                )

                media = [
                    {
                        "id": item.id,
                        "media_url": item.media_url,
                        "media_type": item.media_type,
                        "is_duplicate": item.is_duplicate,
                        "created_at": item.created_at,
                    }
                    for item in report_media
                ]

            enriched_sources.append(
                {
                    "id": source.id,
                    "event_id": source.event_id,
                    "source_type": source_type,
                    "source_id": source.source_id,
                    "confidence_score": source.confidence_score,
                    "evidence_note": source.evidence_note,
                    "created_at": source.created_at,
                    "media": media,
                }
            )

        return enriched_sources

    # ============================================================
    # MODERATE EVENT
    # ============================================================

    async def moderate_event(
        self,
        event_id: int,
        status: str,
        moderator_notes: Optional[str] = None,
    ) -> HazardEvent:
        """
        Change an event's moderation status and optionally
        append moderator notes to its description.
        """
        if not isinstance(status, str):
            raise ValueError("Event status must be a string")

        normalized_status = status.strip().upper()

        if normalized_status not in ALLOWED_EVENT_STATUSES:
            raise ValueError(
                "Invalid event status. Allowed values: "
                f"{sorted(ALLOWED_EVENT_STATUSES)}"
            )

        event = await self._get_existing_event(event_id)

        event.status = normalized_status

        # Append notes only when the moderator supplies non-empty text.
        if moderator_notes is not None:
            notes = moderator_notes.strip()

            if notes:
                existing_description = (
                    event.description.strip()
                    if event.description
                    else ""
                )

                note_section = f"Moderator notes: {notes}"

                event.description = (
                    f"{existing_description}\n{note_section}"
                    if existing_description
                    else note_section
                )

        try:
            await self.event_repo.update_event(event)
            await self.event_repo.session.commit()
        except Exception:
            await self.event_repo.session.rollback()
            raise

        return event

    # ============================================================
    # VERIFY EVENT
    # ============================================================

    async def verify_event(
        self,
        event_id: int,
        moderator_notes: Optional[str] = None,
    ) -> HazardEvent:
        """
        Mark a hazard event as VERIFIED.
        """
        return await self.moderate_event(
            event_id=event_id,
            status="VERIFIED",
            moderator_notes=moderator_notes,
        )

    # ============================================================
    # REJECT EVENT
    # ============================================================

    async def reject_event(
        self,
        event_id: int,
        moderator_notes: Optional[str] = None,
    ) -> HazardEvent:
        """
        Mark a hazard event as REJECTED.
        """
        return await self.moderate_event(
            event_id=event_id,
            status="REJECTED",
            moderator_notes=moderator_notes,
        )
