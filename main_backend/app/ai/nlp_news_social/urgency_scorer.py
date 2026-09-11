import re
from typing import Tuple
from app.models.role import SeverityLevel

URGENT_TERMS = ["red alert", "emergency", "evacuate", "danger", "critical", "severe", "life threatening", "warning", "catastrophic", "immediate"]
MODERATE_TERMS = ["caution", "advisory", "alert", "watch", "moderate", "prepare", "rough"]

def score_urgency_and_severity(text: str) -> Tuple[float, SeverityLevel, bool]:
    """
    Compute an urgency index (0.0 to 1.0), assign SeverityLevel, 
    and identify if the text represents breaking news.
    """
    clean_text = text.lower()
    score = 0.20
    is_breaking = False

    for term in URGENT_TERMS:
        if term in clean_text:
            score += 0.35
            is_breaking = True

    for term in MODERATE_TERMS:
        if term in clean_text:
            score += 0.15

    score = min(1.0, score)

    if score >= 0.75:
        severity = SeverityLevel.EXTREME
    elif score >= 0.50:
        severity = SeverityLevel.HIGH
    elif score >= 0.30:
        severity = SeverityLevel.MEDIUM
    else:
        severity = SeverityLevel.LOW

    return round(score, 2), severity, is_breaking
