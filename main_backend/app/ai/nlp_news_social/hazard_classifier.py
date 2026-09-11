import re
from typing import Optional
from app.models.role import HazardType

HAZARD_KEYWORDS = {
    HazardType.CYCLONE: [
        "cyclone", "cyclones", "cyclonic", "hurricane", "hurricanes", "typhoon", "typhoons",
        "storm", "storms", "deep depression", "gale", "gales", "landfall"
    ],
    HazardType.HIGH_WAVE: [
        "high wave", "high waves", "huge waves", "rough sea", "rough seas", "swell", "swells",
        "sea surge", "choppy water", "giant wave", "giant waves"
    ],
    HazardType.COASTAL_FLOOD: [
        "flood", "flooding", "floods", "inundation", "inundated", "waterlogged", "waterlogging",
        "high tide flood", "sea water intrusion", "submerged"
    ],
    HazardType.STORM_SURGE: [
        "storm surge", "tidal surge", "sea rise"
    ],
    HazardType.TSUNAMI: [
        "tsunami", "tsunamis", "seismic sea wave", "underwater earthquake"
    ],
    HazardType.EROSION: [
        "coastal erosion", "beach erosion", "embankment breach", "shore erosion"
    ]
}

def classify_hazard_text(text: str) -> Optional[HazardType]:
    """Classify disaster text into a HazardType based on semantic keywords."""
    clean_text = text.lower()
    for hazard_type, keywords in HAZARD_KEYWORDS.items():
        for kw in keywords:
            if re.search(r'\b' + re.escape(kw) + r'\b', clean_text):
                return hazard_type
    return None
