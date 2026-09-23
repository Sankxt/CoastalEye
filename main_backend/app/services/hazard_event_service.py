from typing import List

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.hazard_event import HazardEvent
from app.models.event_source import EventSource

from app.repositories.hazard_event_repository import HazardEventRepository
from app.repositories.event_source_repository import EventSourceRepository
from app.repositories.report_repository import ReportRepository


class HazardEventService:
    """
    Service for viewing and moderating correlated hazard events.
    """

    def __init__(self, session: AsyncSession):
        self.event_repo = HazardEventRepository(session)
        self.source_repo = EventSourceRepository(session)
        self.report_repo = ReportRepository(session)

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

        return await self.event_repo.get_recent_events(limit=limit)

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

        event = await self.event_repo.get_event(event_id)

        if not event:
            raise ValueError("Hazard event not found")

        return event

    # ============================================================
    # GET EVENT SOURCES
    # ============================================================

    async def get_event_sources(
        self,
        event_id: int,
    ) -> List[dict]:
        """
        Return all evidence sources attached to a
        hazard event.

        For HAZARD_REPORT sources, this method also loads
        the media attached to the corresponding hazard report.

        Example:

            EventSource
                source_type = HAZARD_REPORT
                source_id   = 9

        will load:

            Report #9
                |
                +-- Image
                +-- Video
                +-- Image

        Social-media sources do not have ReportMedia,
        so their media list remains empty.
        """

        # --------------------------------------------------------
        # Verify that the event exists
        # --------------------------------------------------------

        event = await self.event_repo.get_event(event_id)

        if not event:
            raise ValueError("Hazard event not found")

        # --------------------------------------------------------
        # Get evidence sources
        # --------------------------------------------------------

        sources = await self.source_repo.get_event_sources(event_id)

        enriched_sources: List[dict] = []

        # --------------------------------------------------------
        # Enrich every source with media
        # --------------------------------------------------------

        for source in sources:

            media = []

            # ----------------------------------------------------
            # Citizen hazard report source
            # ----------------------------------------------------

            if source.source_type == "HAZARD_REPORT":

                report_media = await self.report_repo.get_media_by_report_id(
                    source.source_id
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

            # ----------------------------------------------------
            # Convert EventSource to response dictionary
            # ----------------------------------------------------

            enriched_sources.append(
                {
                    "id": source.id,
                    "event_id": source.event_id,
                    "source_type": source.source_type,
                    "source_id": source.source_id,
                    "confidence_score": source.confidence_score,
                    "evidence_note": source.evidence_note,
                    "created_at": source.created_at,
                    # New field added for citizen evidence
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
        moderator_notes: str | None = None,
    ) -> HazardEvent:
        """
        Change the moderation status of a hazard event.
        """

        allowed_statuses = {
            "DETECTED",
            "UNDER_REVIEW",
            "VERIFIED",
            "REJECTED",
        }

        # --------------------------------------------------------
        # Validate status
        # --------------------------------------------------------

        if status not in allowed_statuses:
            raise ValueError(
                "Invalid event status. "
                f"Allowed values: "
                f"{sorted(allowed_statuses)}"
            )

        # --------------------------------------------------------
        # Get event
        # --------------------------------------------------------

        event = await self.event_repo.get_event(event_id)

        if not event:
            raise ValueError("Hazard event not found")

        # --------------------------------------------------------
        # Update status
        # --------------------------------------------------------

        event.status = status

        # --------------------------------------------------------
        # Save moderator notes
        # --------------------------------------------------------

        if moderator_notes:

            event.description = (
                f"{event.description or ''}\n" f"Moderator notes: {moderator_notes}"
            ).strip()

        # --------------------------------------------------------
        # Save event
        # --------------------------------------------------------

        await self.event_repo.update_event(event)

        return event

    # ============================================================
    # VERIFY EVENT
    # ============================================================

    async def verify_event(
        self,
        event_id: int,
        moderator_notes: str | None = None,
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
        moderator_notes: str | None = None,
    ) -> HazardEvent:
        """
        Mark a hazard event as REJECTED.
        """

        return await self.moderate_event(
            event_id=event_id,
            status="REJECTED",
            moderator_notes=moderator_notes,
        )
