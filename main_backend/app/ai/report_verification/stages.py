import io
import re
from datetime import datetime
from typing import Any, Optional

from PIL import Image, UnidentifiedImageError

from app.ai.nlp_news_social.hazard_classifier import (
    HAZARD_KEYWORDS,
    classify_hazard_text,
)
from app.ai.nlp_news_social.ner_location_extractor import extract_coastal_location
from app.models.role import HazardType
from app.utils.geo import haversine_distance_km

SEVERITY_TERMS = {
    "extreme": ("catastrophic", "life-threatening", "extreme"),
    "high": ("severe", "major", "dangerous", "critical"),
    "medium": ("significant", "moderate", "substantial"),
    "low": ("minor", "small", "limited"),
}
TIME_REFERENCE_PATTERN = re.compile(
    r"\b(?:today|yesterday|this morning|this afternoon|tonight|last night|"
    r"last week|this week|at \d{1,2}(?::\d{2})?\s*(?:am|pm)?)\b",
    re.IGNORECASE,
)
NEGATION_PATTERN = re.compile(r"\b(?:no|not|never|without|didn't|did not)\b")


def analyze_image(image_bytes: Optional[bytes]) -> dict[str, Any]:
    if image_bytes is None:
        return {
            "status": "NOT_PROVIDED",
            "model_name": None,
            "model_version": None,
            "predicted_class": None,
            "confidence": None,
            "explanation": "No image evidence was submitted.",
        }

    if not image_bytes:
        return {
            "status": "INVALID",
            "model_name": None,
            "model_version": None,
            "predicted_class": None,
            "confidence": None,
            "explanation": "The image evidence is empty.",
        }

    try:
        with Image.open(io.BytesIO(image_bytes)) as image:
            image.verify()
        with Image.open(io.BytesIO(image_bytes)) as image:
            image.load()
            image_format = image.format
            width, height = image.size
    except (
        Image.DecompressionBombError,
        Image.DecompressionBombWarning,
        OSError,
        UnidentifiedImageError,
    ):
        return {
            "status": "INVALID",
            "model_name": None,
            "model_version": None,
            "predicted_class": None,
            "confidence": None,
            "explanation": "The image content could not be decoded safely.",
        }

    return {
        "status": "MODEL_NOT_CONFIGURED",
        "model_name": None,
        "model_version": None,
        "predicted_class": None,
        "confidence": None,
        "image_format": image_format,
        "width": width,
        "height": height,
        "explanation": (
            "The image is valid, but no evaluated coastal-hazard classifier "
            "is configured. Image relevance is therefore inconclusive."
        ),
    }


def analyze_report_text(
    title: str,
    description: str,
    reported_hazard: HazardType,
    location_name: Optional[str],
) -> dict[str, Any]:
    text = " ".join(part for part in (title, description) if part).strip()
    normalized = " ".join(text.casefold().split())

    extracted_terms: list[str] = []
    matching_hazards: list[str] = []
    for hazard_type, terms in HAZARD_KEYWORDS.items():
        matches = [
            term
            for term in terms
            if re.search(rf"(?<!\w){re.escape(term.casefold())}(?!\w)", normalized)
        ]
        if matches:
            matching_hazards.append(hazard_type.value)
            extracted_terms.extend(matches)

    detected_hazard = classify_hazard_text(text)
    if detected_hazard == reported_hazard:
        relevance_score: Optional[float] = 80.0
        status = "RELEVANT"
        explanation = "Existing hazard-text rules found language matching the reported hazard."
    elif detected_hazard is not None:
        relevance_score = 25.0
        status = "HAZARD_MISMATCH"
        explanation = (
            f"Text rules detected {detected_hazard.value}, which differs "
            f"from the reported {reported_hazard.value}."
        )
    elif extracted_terms:
        relevance_score = None
        status = "INCONCLUSIVE"
        explanation = (
            "Hazard terms were found, but existing text rules could not "
            "confirm an active incident."
        )
    else:
        relevance_score = None
        status = "INCONCLUSIVE"
        explanation = (
            "No supported hazard terms were identified; this is not treated "
            "as evidence that the report is false."
        )

    lower_text = normalized
    severity_indicators = [
        {"level": level, "terms": [term for term in terms if term in lower_text]}
        for level, terms in SEVERITY_TERMS.items()
        if any(term in lower_text for term in terms)
    ]
    time_references = list(dict.fromkeys(TIME_REFERENCE_PATTERN.findall(text)))
    extracted_location = extract_coastal_location(text)
    location_reference = (
        {
            "name": extracted_location[0],
            "latitude": extracted_location[1],
            "longitude": extracted_location[2],
        }
        if extracted_location[0] is not None
        else None
    )
    repeated_terms = sorted(
        {
            term
            for term in set(normalized.split())
            if len(term) >= 5 and normalized.split().count(term) >= 4
        }
    )
    contradiction = bool(
        extracted_terms
        and NEGATION_PATTERN.search(normalized)
        and any(
            re.search(
                rf"\b(?:no|not|never|without)\s+(?:\w+\s+){{0,3}}{re.escape(term)}\b",
                normalized,
            )
            for term in extracted_terms
        )
    )

    return {
        "status": status,
        "detected_hazard": detected_hazard.value if detected_hazard else None,
        "matched_hazard_types": matching_hazards,
        "extracted_hazard_terms": sorted(set(extracted_terms)),
        "severity_indicators": severity_indicators,
        "location_reference": location_reference,
        "time_references": time_references,
        "repetitive_terms": repeated_terms,
        "possible_contradiction": contradiction,
        "relevance_score": relevance_score,
        "explanation": explanation,
        "processing_status": "COMPLETED",
        "method": "existing rule-based hazard text classifier",
    }


def validate_geography(
    latitude: float,
    longitude: float,
    location_reference: Optional[dict[str, Any]],
    max_location_distance_km: float = 50.0,
) -> dict[str, Any]:
    if not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        return {
            "status": "INVALID_COORDINATES",
            "score": 0.0,
            "location_distance_km": None,
            "coastal_geofence": "NOT_CONFIGURED",
            "explanation": "Coordinates are outside valid latitude/longitude ranges.",
        }

    distance = None
    if location_reference:
        distance = round(
            haversine_distance_km(
                latitude,
                longitude,
                location_reference["latitude"],
                location_reference["longitude"],
            ),
            2,
        )
        if distance > max_location_distance_km:
            return {
                "status": "LOCATION_CONFLICT",
                "score": 0.0,
                "location_distance_km": distance,
                "coastal_geofence": "NOT_CONFIGURED",
                "explanation": (
                    "The recognized location reference is distant from the "
                    "submitted coordinates; moderator review is recommended."
                ),
            }

    return {
        "status": "COORDINATES_VALID",
        "score": 80.0 if location_reference else None,
        "location_distance_km": distance,
        "coastal_geofence": "NOT_CONFIGURED",
        "explanation": (
            "Coordinates are within valid ranges. No authoritative coastal "
            "boundary dataset is configured."
        ),
    }


def validate_temporal(
    incident_datetime: Optional[datetime],
    now: datetime,
    maximum_age_days: int,
) -> dict[str, Any]:
    if incident_datetime is None:
        return {
            "status": "NOT_PROVIDED",
            "score": None,
            "age_days": None,
            "explanation": "No incident time was provided; no temporal penalty was applied.",
        }

    incident_time = incident_datetime.replace(tzinfo=None)
    current_time = now.replace(tzinfo=None)
    if incident_time > current_time:
        return {
            "status": "FUTURE_TIME",
            "score": 0.0,
            "age_days": None,
            "explanation": "The incident time is in the future.",
        }

    age_days = (current_time - incident_time).total_seconds() / 86400
    if age_days > maximum_age_days:
        return {
            "status": "OLD_INCIDENT",
            "score": 35.0,
            "age_days": round(age_days, 2),
            "explanation": (
                f"The incident is older than the {maximum_age_days}-day "
                "review window."
            ),
        }

    return {
        "status": "RECENT_INCIDENT",
        "score": 80.0,
        "age_days": round(age_days, 2),
        "explanation": "The reported incident time is within the configured review window.",
    }


def aggregate_evidence(
    baseline: dict[str, Any],
    text: dict[str, Any],
    geography: dict[str, Any],
    temporal: dict[str, Any],
    duplicates: list[dict[str, Any]],
    reporter_trust_score: float,
) -> dict[str, Any]:
    evidence_scores = [
        ("rule_baseline", baseline.get("confidence_score"), 0.45),
        ("text_relevance", text.get("relevance_score"), 0.20),
        ("geographic_consistency", geography.get("score"), 0.15),
        ("temporal_consistency", temporal.get("score"), 0.10),
        (
            "duplicate_similarity",
            min(100.0 - item["similarity"] * 100 for item in duplicates)
            if duplicates
            else None,
            0.10,
        ),
    ]
    available = [
        (name, float(score) * (100.0 if name == "rule_baseline" else 1.0), weight)
        for name, score, weight in evidence_scores
        if score is not None
    ]
    total_weight = sum(weight for _, _, weight in available)
    assessment_score = (
        round(sum(score * weight for _, score, weight in available) / total_weight, 1)
        if total_weight
        else None
    )

    if assessment_score is None:
        assessment_category = "INSUFFICIENT_EVIDENCE"
    elif assessment_score >= 70:
        assessment_category = "STRONGER_SUPPORT"
    elif assessment_score >= 45:
        assessment_category = "MIXED_EVIDENCE"
    else:
        assessment_category = "LOWER_SUPPORT"

    supporting_reasons: list[str] = []
    reducing_reasons: list[str] = []
    if baseline.get("weather_supported"):
        supporting_reasons.append("Available weather observations support the reported hazard.")
    if baseline.get("crowd_corroborations", 0):
        supporting_reasons.append(
            f"{baseline['crowd_corroborations']} nearby report(s) provide corroborating evidence."
        )
    if text.get("status") == "RELEVANT":
        supporting_reasons.append(text["explanation"])
    if geography.get("status") == "LOCATION_CONFLICT":
        reducing_reasons.append(geography["explanation"])
    if temporal.get("status") == "OLD_INCIDENT":
        reducing_reasons.append(temporal["explanation"])
    if duplicates:
        reducing_reasons.append(
            f"{len(duplicates)} possible duplicate report(s) require moderator comparison."
        )
    if text.get("status") == "HAZARD_MISMATCH":
        reducing_reasons.append(text["explanation"])

    return {
        "assessment_score": assessment_score,
        "assessment_category": assessment_category,
        "recommendation": "HUMAN_REVIEW",
        "score_is_calibrated_probability": False,
        "score_weights": {
            name: weight
            for name, _, weight in evidence_scores
        },
        "available_evidence_scores": {
            name: score
            for name, score, _ in available
        },
        "reporter_trust_score_for_prioritization": round(reporter_trust_score, 1),
        "supporting_reasons": supporting_reasons,
        "confidence_reducing_reasons": reducing_reasons,
        "missing_evidence_policy": (
            "Unavailable or unsubmitted evidence is excluded, not scored negatively."
        ),
    }
