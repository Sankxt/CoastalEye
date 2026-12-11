import pytest
from app.models.role import HazardType, ReportStatus
from app.ai.report_verification.verifier import ReportVerifierAI

def test_report_verifier_ai():
    verifier = ReportVerifierAI()

    # Scenario 1: Highly corroborated cyclone report with matching high wind weather
    res1 = verifier.compute_verification_score(
        hazard_type=HazardType.CYCLONE,
        user_trust_score=85.0,
        weather_data={"wind_speed": 75.0, "pressure": 978.0},
        corroborating_reports_count=3,
        has_media=True,
        is_duplicate_media=False
    )
    assert res1["status"] == ReportStatus.VERIFIED
    assert res1["confidence_score"] >= 0.75
    assert res1["weather_supported"] is True

    # Scenario 2: Unverified flood claim during dry calm weather with duplicate image
    res2 = verifier.compute_verification_score(
        hazard_type=HazardType.COASTAL_FLOOD,
        user_trust_score=30.0,
        weather_data={"rainfall": 0.0, "wave_height": 0.4},
        corroborating_reports_count=0,
        has_media=True,
        is_duplicate_media=True
    )
    assert res2["status"] == ReportStatus.REJECTED
    assert res2["confidence_score"] < 0.40
    assert res2["weather_penalty"] is True
    assert res2["is_duplicate_media"] is True


def test_unverified_reporter_reputation_does_not_increase_ai_confidence():
    verifier = ReportVerifierAI()
    common_inputs = {
        "hazard_type": HazardType.COASTAL_FLOOD,
        "user_trust_score": 85.0,
        "weather_data": None,
        "corroborating_reports_count": 0,
    }

    verified = verifier.compute_verification_score(
        **common_inputs,
        is_reporter_verified=True,
    )
    unverified = verifier.compute_verification_score(
        **common_inputs,
        is_reporter_verified=False,
    )

    assert unverified["confidence_score"] < verified["confidence_score"]
