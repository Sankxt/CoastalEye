import pytest

from app.models.hazard_report import HazardReport
from app.models.social_media import SocialMediaPost
from app.models.role import HazardType, SeverityLevel
from app.repositories.report_repository import ReportRepository
from app.repositories.social_repository import SocialRepository
from app.services.correlation_service import CorrelationService


@pytest.mark.asyncio
async def test_correlation_service_can_be_created(async_session):
    service = CorrelationService(async_session)

    assert service is not None


@pytest.mark.asyncio
async def test_report_creates_new_event(async_session):
    report_repo = ReportRepository(async_session)
    service = CorrelationService(async_session)

    report = HazardReport(
        user_id=1,
        hazard_type=HazardType.COASTAL_FLOOD,
        severity=SeverityLevel.HIGH,
        description="Water flooding the coastal road",
        latitude=18.9400,
        longitude=72.8200,
        crowd_confidence_score=0.8,
    )

    report = await report_repo.create(report)

    event = await service.correlate_hazard_report(report)

    assert report.id is not None
    assert event.id is not None
    assert event.hazard_type == HazardType.COASTAL_FLOOD
    assert event.source_count == 1
    assert event.confidence_score > 0


@pytest.mark.asyncio
async def test_social_post_correlates_with_existing_event(async_session):
    report_repo = ReportRepository(async_session)
    social_repo = SocialRepository(async_session)
    service = CorrelationService(async_session)

    # First source: citizen report
    report = HazardReport(
        user_id=1,
        hazard_type=HazardType.COASTAL_FLOOD,
        severity=SeverityLevel.HIGH,
        description="Flooding reported near the coastal road",
        latitude=18.9400,
        longitude=72.8200,
        crowd_confidence_score=0.8,
    )

    report = await report_repo.create(report)

    first_event = await service.correlate_hazard_report(report)

    # Second source: nearby social-media post
    social_post = SocialMediaPost(
        platform="Twitter/X",
        post_id="test-post-001",
        author="test_user",
        content="Flooding reported near the coastal road",
        detected_hazard=HazardType.COASTAL_FLOOD,
        extracted_location="Mumbai",
        latitude=18.9450,
        longitude=72.8230,
        sentiment_score=-0.7,
        urgency_score=0.9,
        severity=SeverityLevel.HIGH,
    )

    social_post = await social_repo.save_post(social_post)

    second_event = await service.correlate_social_post(social_post)

    # Both sources should belong to the same real-world event.
    assert first_event.id == second_event.id

    # The event should now have two evidence sources.
    assert second_event.source_count == 2

    # Multiple sources should increase the event confidence.
    assert second_event.confidence_score > 0.8
