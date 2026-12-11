import io
from datetime import datetime, timedelta

from PIL import Image

from app.ai.report_verification.stages import (
    aggregate_evidence,
    analyze_image,
    analyze_report_text,
    validate_geography,
    validate_temporal,
)
from app.models.role import HazardType
from app.utils.time import utc_now_naive


def make_jpeg() -> bytes:
    output = io.BytesIO()
    Image.new("RGB", (4, 3), (30, 120, 180)).save(output, format="JPEG")
    return output.getvalue()


def test_image_analysis_validates_content_without_claiming_unavailable_model():
    result = analyze_image(make_jpeg())

    assert result["status"] == "MODEL_NOT_CONFIGURED"
    assert result["predicted_class"] is None
    assert result["confidence"] is None
    assert result["width"] == 4
    assert analyze_image(b"not an image")["status"] == "INVALID"
    assert analyze_image(None)["status"] == "NOT_PROVIDED"
    assert analyze_image(b"")["status"] == "INVALID"


def test_text_analysis_reuses_existing_hazard_classifier_and_extracts_context():
    relevant = analyze_report_text(
        "Coastal flooding near Mumbai",
        "Severe water flooding the coastal road at Mumbai this morning.",
        HazardType.COASTAL_FLOOD,
        "Mumbai",
    )
    irrelevant = analyze_report_text(
        "Normal weather",
        "A normal sunny day with people walking.",
        HazardType.COASTAL_FLOOD,
        None,
    )

    assert relevant["status"] == "RELEVANT"
    assert relevant["severity_indicators"][0]["level"] == "high"
    assert relevant["location_reference"]["name"] == "Mumbai"
    assert relevant["time_references"] == ["this morning"]
    assert irrelevant["status"] == "INCONCLUSIVE"
    assert irrelevant["relevance_score"] is None


def test_geographic_and_temporal_validation_are_informative_not_rejecting():
    conflict = validate_geography(
        25.0,
        80.0,
        {"name": "Mumbai", "latitude": 18.922, "longitude": 72.8347},
    )
    no_incident_time = validate_temporal(None, utc_now_naive(), 30)
    old_incident = validate_temporal(
        utc_now_naive() - timedelta(days=60),
        utc_now_naive(),
        30,
    )

    assert conflict["status"] == "LOCATION_CONFLICT"
    assert conflict["coastal_geofence"] == "NOT_CONFIGURED"
    assert no_incident_time["score"] is None
    assert old_incident["status"] == "OLD_INCIDENT"


def test_missing_evidence_is_excluded_from_heuristic_aggregation():
    result = aggregate_evidence(
        baseline={"confidence_score": 0.6, "crowd_corroborations": 0},
        text={"relevance_score": None, "status": "INCONCLUSIVE"},
        geography={"score": None, "status": "COORDINATES_VALID"},
        temporal={"score": None, "status": "NOT_PROVIDED"},
        duplicates=[],
        reporter_trust_score=50.0,
    )

    assert result["assessment_score"] == 60.0
    assert result["score_is_calibrated_probability"] is False
    assert result["available_evidence_scores"] == {"rule_baseline": 60.0}
