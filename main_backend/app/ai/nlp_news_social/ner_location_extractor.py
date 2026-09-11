import re
from typing import Optional, Tuple

COASTAL_LOCATIONS = {
    "mumbai": (18.9220, 72.8347),
    "ratnagiri": (16.9902, 73.3120),
    "alibaug": (18.6414, 72.8722),
    "goa": (15.2993, 74.1240),
    "panaji": (15.4909, 73.8278),
    "chennai": (13.0827, 80.2707),
    "visakhapatnam": (17.6868, 83.2185),
    "vizag": (17.6868, 83.2185),
    "puri": (19.8135, 85.8312),
    "paradip": (20.3165, 86.6114),
    "digha": (21.6266, 87.5075),
    "kochi": (9.9312, 76.2673),
    "mangalore": (12.9141, 74.8560),
    "surat": (21.1702, 72.8311),
    "porbandar": (21.6417, 69.6293),
    "dwarka": (22.2442, 68.9685),
    "kanyakumari": (8.0883, 77.5385)
}

def extract_coastal_location(text: str) -> Tuple[Optional[str], Optional[float], Optional[float]]:
    """
    Named Entity Recognition helper to identify coastal cities, beaches, and ports 
    with their geographic coordinates.
    """
    clean_text = text.lower()
    for loc_name, coords in COASTAL_LOCATIONS.items():
        if re.search(r'\b' + re.escape(loc_name) + r'\b', clean_text):
            return loc_name.title(), coords[0], coords[1]
    return None, None, None
