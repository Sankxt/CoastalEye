import re
from typing import List, Optional, Tuple


# ============================================================
# Known locations with representative coordinates
# ============================================================

COASTAL_LOCATIONS = {

    # -------------------------
    # India - West Coast
    # -------------------------
    "mumbai": (18.9220, 72.8347),
    "ratnagiri": (16.9902, 73.3120),
    "alibaug": (18.6414, 72.8722),
    "goa": (15.2993, 74.1240),
    "panaji": (15.4909, 73.8278),
    "surat": (21.1702, 72.8311),
    "porbandar": (21.6417, 69.6293),
    "dwarka": (22.2442, 68.9685),
    "kochi": (9.9312, 76.2673),
    "mangalore": (12.9141, 74.8560),
    "kanyakumari": (8.0883, 77.5385),

    # -------------------------
    # India - East Coast
    # -------------------------
    "chennai": (13.0827, 80.2707),
    "visakhapatnam": (17.6868, 83.2185),
    "vizag": (17.6868, 83.2185),
    "puri": (19.8135, 85.8312),
    "paradip": (20.3165, 86.6114),
    "digha": (21.6266, 87.5075),

    # -------------------------
    # Major Indian regions
    # -------------------------
    "india": (20.5937, 78.9629),
    "odisha": (20.9517, 85.0985),
    "andhra pradesh": (15.9129, 79.7400),
    "west bengal": (22.9868, 87.8550),
    "tamil nadu": (11.1271, 78.6569),
    "kerala": (10.8505, 76.2711),
    "goa state": (15.2993, 74.1240),
    "gujarat": (22.2585, 71.1924),
    "maharashtra": (19.7515, 75.7139),

    # -------------------------
    # Major water bodies
    # -------------------------
    "bay of bengal": (15.0000, 88.0000),
    "arabian sea": (15.0000, 70.0000),

    # -------------------------
    # International locations
    # -------------------------
    "nepal": (28.3949, 84.1240),
    "japan": (36.2048, 138.2529),
    "hawaii": (19.8968, -155.5828),
}


# ============================================================
# Location categories
# ============================================================

CITY_LOCATIONS = {
    "mumbai",
    "ratnagiri",
    "alibaug",
    "goa",
    "panaji",
    "surat",
    "porbandar",
    "dwarka",
    "kochi",
    "mangalore",
    "kanyakumari",
    "chennai",
    "visakhapatnam",
    "vizag",
    "puri",
    "paradip",
    "digha",
}


REGION_LOCATIONS = {
    "india",
    "odisha",
    "andhra pradesh",
    "west bengal",
    "tamil nadu",
    "kerala",
    "goa state",
    "gujarat",
    "maharashtra",
    "nepal",
    "japan",
    "hawaii",
}


WATER_LOCATIONS = {
    "bay of bengal",
    "arabian sea",
}


# ============================================================
# Goa-specific context
# ============================================================

GOA_INDIAN_CONTEXT = {
    "india",
    "indian",
    "maharashtra",
    "karnataka",
    "kerala",
    "mumbai",
    "ratnagiri",
    "alibaug",
    "panaji",
    "arabian sea",
    "west coast",
    "konkan",
    "goa coast",
    "goa coastline",
    "goa beach",
    "goa beaches",
    "goa government",
    "goa airport",
    "goa weather",
    "goa alert",
    "goa warning",
    "goa cyclone",
    "goa flood",
    "goa storm",
    "goa rainfall",
    "goa landfall",
}


# ============================================================
# Hazard/event words
#
# These are intentionally broad. The hazard classifier remains
# responsible for deciding the actual HazardType.
# ============================================================

EVENT_KEYWORDS = {
    "cyclone",
    "cyclonic",
    "hurricane",
    "typhoon",
    "tropical storm",
    "tropical cyclone",
    "tropical depression",
    "storm",
    "landfall",

    "flood",
    "flooding",
    "floods",
    "flash flood",
    "flash flooding",
    "coastal flood",
    "coastal flooding",
    "inundation",
    "inundated",

    "storm surge",
    "tidal surge",
    "surge",

    "tsunami",

    "erosion",
    "coastal erosion",
    "beach erosion",
    "shore erosion",
    "shoreline erosion",

    "high tide",
    "king tide",

    "high wave",
    "high waves",
    "heavy wave",
    "heavy waves",
    "huge wave",
    "huge waves",
    "giant wave",
    "giant waves",
    "large wave",
    "large waves",
    "massive wave",
    "massive waves",

    "rough sea",
    "rough seas",
    "rough ocean",
    "choppy sea",
    "choppy seas",
    "heavy sea",
    "heavy seas",

    "oil spill",
    "oil leak",
    "oil leakage",
    "oil slick",
    "fuel spill",

    "floating debris",
    "marine debris",
    "sea debris",
    "ocean debris",
    "floating waste",
    "floating garbage",
    "floating trash",

    "strong wind",
    "strong winds",
    "high wind",
    "high winds",
    "damaging wind",
    "damaging winds",
    "severe wind",
    "severe winds",
    "gale force winds",
    "gusty winds",
}


# ============================================================
# Location association phrases
#
# These are the linguistic constructions most commonly used
# in social/news posts to associate an event with a location.
# ============================================================

LOCATION_RELATION_PATTERNS = [
    # "flood in Mumbai"
    # "cyclone in Goa"
    r"\b(?:in|inside|within)\s+(?P<location>[A-Za-z]+(?:\s+[A-Za-z]+){0,2})",

    # "flood near Mumbai"
    # "cyclone near Goa"
    r"\b(?:near|nearby|around|close to|along)\s+(?P<location>[A-Za-z]+(?:\s+[A-Za-z]+){0,2})",

    # "warning for Mumbai"
    # "alert for Odisha"
    r"\b(?:for|over|across)\s+(?P<location>[A-Za-z]+(?:\s+[A-Za-z]+){0,2})",

    # "cyclone affecting Mumbai"
    r"\b(?:affecting|hits|hit|hitting|strikes|struck|approaching)\s+(?P<location>[A-Za-z]+(?:\s+[A-Za-z]+){0,2})",

    # "off Mumbai"
    # "off the coast of Goa"
    r"\b(?:off|outside)\s+(?:the\s+coast\s+of\s+)?(?P<location>[A-Za-z]+(?:\s+[A-Za-z]+){0,2})",

    # "Mumbai coast"
    # "Goa coast"
    r"\b(?P<location>[A-Za-z]+(?:\s+[A-Za-z]+){0,2})\s+(?:coast|coastline|shore|shoreline|beach)",
]


# ============================================================
# Helper functions
# ============================================================

def _location_pattern(location: str) -> str:
    """
    Create a whole-word regex for a location.
    """

    return (
        r"(?<![A-Za-z])"
        + re.escape(location)
        + r"(?![A-Za-z])"
    )


def _display_name(location: str) -> str:
    """
    Convert internal location name to readable form.
    """

    special_names = {
        "mumbai": "Mumbai",
        "ratnagiri": "Ratnagiri",
        "alibaug": "Alibaug",
        "goa": "Goa",
        "panaji": "Panaji",
        "surat": "Surat",
        "porbandar": "Porbandar",
        "dwarka": "Dwarka",
        "kochi": "Kochi",
        "mangalore": "Mangalore",
        "kanyakumari": "Kanyakumari",
        "chennai": "Chennai",
        "visakhapatnam": "Visakhapatnam",
        "vizag": "Vizag",
        "puri": "Puri",
        "paradip": "Paradip",
        "digha": "Digha",
        "india": "India",
        "odisha": "Odisha",
        "andhra pradesh": "Andhra Pradesh",
        "west bengal": "West Bengal",
        "tamil nadu": "Tamil Nadu",
        "kerala": "Kerala",
        "goa state": "Goa State",
        "gujarat": "Gujarat",
        "maharashtra": "Maharashtra",
        "bay of bengal": "Bay of Bengal",
        "arabian sea": "Arabian Sea",
        "nepal": "Nepal",
        "japan": "Japan",
        "hawaii": "Hawaii",
    }

    return special_names.get(location, location.title())


def _contains_context_keyword(
    context: str,
    keyword: str,
) -> bool:
    """
    Check whether a context keyword appears as a complete word/phrase.
    """

    pattern = (
        r"(?<![a-z])"
        + re.escape(keyword.lower())
        + r"(?![a-z])"
    )

    return re.search(pattern, context.lower()) is not None


# ============================================================
# Goa disambiguation
# ============================================================

def _is_valid_goa_reference(
    text: str,
    match: re.Match,
) -> bool:
    """
    Determine whether 'Goa' refers to Goa, India.

    Examples:

        Cyclone approaching Goa, India -> True
        Cyclone warning for Goa       -> True
        GOA trough in Washington      -> False
    """

    start = match.start()
    end = match.end()

    matched_text = text[start:end]

    is_uppercase_acronym = matched_text == "GOA"

    context_start = max(0, start - 150)
    context_end = min(len(text), end + 150)

    context = text[
        context_start:context_end
    ].lower()

    for keyword in GOA_INDIAN_CONTEXT:
        if _contains_context_keyword(
            context,
            keyword,
        ):
            return True

    explicit_goa_context = [
        "goa coast",
        "goa coastline",
        "goa beach",
        "goa beaches",
        "goa airport",
        "goa government",
        "goa weather",
        "goa alert",
        "goa warning",
        "goa cyclone",
        "goa flood",
        "goa storm",
        "goa rainfall",
        "goa landfall",
    ]

    for phrase in explicit_goa_context:
        if phrase in context:
            return True

    if is_uppercase_acronym:
        return False

    return True


# ============================================================
# Find every occurrence of every known location
# ============================================================

def _find_location_occurrences(
    text: str,
) -> List[dict]:
    """
    Return every occurrence of every known location.

    Each item contains:

        location
        display_name
        start
        end
        latitude
        longitude
        location_type
    """

    if not text:
        return []

    occurrences = []

    sorted_locations = sorted(
        COASTAL_LOCATIONS.items(),
        key=lambda item: len(item[0]),
        reverse=True,
    )

    for location, coords in sorted_locations:

        pattern = _location_pattern(location)

        for match in re.finditer(
            pattern,
            text,
            re.IGNORECASE,
        ):

            # ------------------------------------------------
            # Special Goa handling
            # ------------------------------------------------

            if location == "goa":

                if not _is_valid_goa_reference(
                    text,
                    match,
                ):
                    continue

            # ------------------------------------------------
            # Determine location type
            # ------------------------------------------------

            if location in CITY_LOCATIONS:
                location_type = "CITY"

            elif location in WATER_LOCATIONS:
                location_type = "WATER"

            else:
                location_type = "REGION"

            occurrences.append(
                {
                    "location": location,
                    "display_name": _display_name(location),
                    "start": match.start(),
                    "end": match.end(),
                    "latitude": coords[0],
                    "longitude": coords[1],
                    "location_type": location_type,
                }
            )

    # Remove duplicate overlapping occurrences.
    #
    # Example:
    # "Goa State"
    #
    # should not produce both:
    # "Goa State"
    # "Goa"
    occurrences.sort(
        key=lambda item: (
            item["start"],
            -(item["end"] - item["start"]),
        )
    )

    filtered = []

    for occurrence in occurrences:

        overlaps = False

        for existing in filtered:

            if (
                occurrence["start"] < existing["end"]
                and occurrence["end"] > existing["start"]
            ):
                overlaps = True
                break

        if not overlaps:
            filtered.append(occurrence)

    return filtered


# ============================================================
# Extract ALL locations
# ============================================================

def extract_all_coastal_locations(
    text: str,
) -> List[Tuple[str, float, float, str]]:
    """
    Extract all known locations from text.

    Returns:

        [
            (
                location_name,
                latitude,
                longitude,
                location_type
            ),
            ...
        ]

    Location types:

        CITY
        REGION
        WATER
    """

    occurrences = _find_location_occurrences(text)

    return [
        (
            item["display_name"],
            item["latitude"],
            item["longitude"],
            item["location_type"],
        )
        for item in occurrences
    ]


# ============================================================
# Hazard/event detection inside text
# ============================================================

def _find_event_positions(
    text: str,
) -> List[Tuple[int, int]]:
    """
    Find positions of event/hazard wording.

    This does NOT classify the hazard.
    The hazard classifier remains responsible for that.

    This function is only used to determine which location
    is geographically/linguistically associated with the event.
    """

    if not text:
        return []

    positions = []

    for keyword in sorted(
        EVENT_KEYWORDS,
        key=len,
        reverse=True,
    ):

        pattern = (
            r"(?<![A-Za-z])"
            + re.escape(keyword)
            + r"(?![A-Za-z])"
        )

        for match in re.finditer(
            pattern,
            text,
            re.IGNORECASE,
        ):
            positions.append(
                (
                    match.start(),
                    match.end(),
                )
            )

    return positions


# ============================================================
# Location association scoring
# ============================================================

def _score_location_association(
    text: str,
    occurrence: dict,
    event_positions: List[Tuple[int, int]],
) -> float:
    """
    Score how strongly a location is associated with an event.

    Higher score = stronger event/location relationship.
    """

    location_start = occurrence["start"]
    location_end = occurrence["end"]

    score = 0.0

    # --------------------------------------------------------
    # Base score by location type
    #
    # City is more precise than region/water.
    # --------------------------------------------------------

    if occurrence["location_type"] == "CITY":
        score += 3.0

    elif occurrence["location_type"] == "REGION":
        score += 2.0

    elif occurrence["location_type"] == "WATER":
        score += 1.0

    # --------------------------------------------------------
    # Find closest hazard/event phrase
    # --------------------------------------------------------

    if event_positions:

        distances = []

        for event_start, event_end in event_positions:

            if location_start >= event_end:
                distance = location_start - event_end

            elif event_start >= location_end:
                distance = event_start - location_end

            else:
                distance = 0

            distances.append(distance)

        nearest_distance = min(distances)

        # Very close:
        #
        # "cyclone in Mumbai"
        #       ^^^^^^^^
        #
        if nearest_distance <= 15:
            score += 10.0

        elif nearest_distance <= 30:
            score += 7.0

        elif nearest_distance <= 60:
            score += 3.0

        elif nearest_distance <= 100:
            score += 0.0

        else:
            score -= 2.0

    # --------------------------------------------------------
    # Explicit relationship phrases
    # --------------------------------------------------------

    local_start = max(
        0,
        location_start - 100,
    )

    local_end = min(
        len(text),
        location_end + 100,
    )

    local_context = text[
        local_start:local_end
    ]

    location_name = re.escape(
        occurrence["location"]
    )

    relation_patterns = [

        # event + in/near/for + location
        rf"\b(?:in|near|around|at|for|over|across|off)\s+"
        rf"{location_name}\b",

        # location + coast
        rf"\b{location_name}\s+"
        rf"(?:coast|coastline|shore|shoreline|beach)\b",

        # event + affecting/approaching + location
        rf"\b(?:affecting|approaching|hits|hit|hitting|"
        rf"strikes|struck)\s+{location_name}\b",
    ]

    for pattern in relation_patterns:

        if re.search(
            pattern,
            local_context,
            re.IGNORECASE,
        ):
            score += 12.0
            break

    # --------------------------------------------------------
    # Exact local phrase:
    #
    # "flood warning in Mumbai"
    #
    # "cyclone approaching Goa"
    # --------------------------------------------------------

    event_pattern = (
        r"(?:"
        + "|".join(
            re.escape(keyword)
            for keyword in sorted(
                EVENT_KEYWORDS,
                key=len,
                reverse=True,
            )
        )
        + r")"
    )

    direct_relation = rf"""
        \b{event_pattern}\b
        .{{0,40}}?
        \b(?:in|near|around|at|for|over|across|off|
        affecting|approaching|hits|hit|hitting|
        strikes|struck)\s+
        {location_name}\b
    """

    if re.search(
        direct_relation,
        local_context,
        re.IGNORECASE | re.VERBOSE,
    ):
        score += 15.0

    return score


# ============================================================
# Select PRIMARY location associated with hazard/event
# ============================================================

def extract_coastal_location(
    text: str,
) -> Tuple[
    Optional[str],
    Optional[float],
    Optional[float],
]:
    """
    Extract the primary location associated with the event.

    Strategy:

        1. Find all known locations.
        2. Find event/hazard phrases.
        3. Score each location according to its proximity
           and linguistic relationship to the event.
        4. Prefer explicitly associated locations.
        5. Fall back to the old CITY > REGION > WATER
           behavior only when there is no event association.

    Example:

        "Flash flood warning in New York. Hot night 26C Mumbai."

    If New York is not in the known location dictionary,
    no location is returned merely because Mumbai appears
    elsewhere in the text.

    Example:

        "Cyclone warning issued for Mumbai."

    -> Mumbai
    """

    if not text:
        return None, None, None

    occurrences = _find_location_occurrences(text)

    if not occurrences:
        return None, None, None

    event_positions = _find_event_positions(text)

    # --------------------------------------------------------
    # If event wording exists, score locations against it.
    # --------------------------------------------------------

    if event_positions:

        scored_locations = []

        for occurrence in occurrences:

            score = _score_location_association(
                text,
                occurrence,
                event_positions,
            )

            scored_locations.append(
                (
                    score,
                    occurrence,
                )
            )

        scored_locations.sort(
            key=lambda item: (
                -item[0],

                # If scores tie, prefer CITY.
                0 if item[1]["location_type"] == "CITY"
                else 1 if item[1]["location_type"] == "REGION"
                else 2,

                # Finally prefer earlier occurrence.
                item[1]["start"],
            )
        )

        best_score, best_location = scored_locations[0]

        # ----------------------------------------------------
        # Safety guard:
        #
        # Do not turn an unrelated known location later in a
        # post into the hazard location.
        #
        # Example:
        #   "Flash flood warning in New York ... 26C Mumbai"
        #
        # Mumbai is known to CoastalEye, but it is not the
        # location of the flood.
        # ----------------------------------------------------
        best_distance = min(
            (
                (
                    best_location["start"] - event_end
                    if best_location["start"] >= event_end
                    else event_start - best_location["end"]
                    if event_start >= best_location["end"]
                    else 0
                )
                for event_start, event_end in event_positions
            ),
            default=10**9,
        )

        if best_score < 8.0 and best_distance > 30:
            return None, None, None

        # ----------------------------------------------------
        # Important:
        #
        # Do not select a random city that is merely mentioned
        # elsewhere in a long social-media post.
        # ----------------------------------------------------

        if best_score >= 8.0:

            return (
                best_location["display_name"],
                best_location["latitude"],
                best_location["longitude"],
            )

        # ----------------------------------------------------
        # No sufficiently strong event/location relationship.
        #
        # Returning no location is safer than creating a
        # geographically incorrect hazard event.
        # ----------------------------------------------------

        return None, None, None

    # --------------------------------------------------------
    # No event wording:
    #
    # preserve the original fallback behavior.
    # --------------------------------------------------------

    priority = {
        "CITY": 0,
        "REGION": 1,
        "WATER": 2,
    }

    occurrences.sort(
        key=lambda item: (
            priority.get(
                item["location_type"],
                99,
            ),
            item["start"],
        )
    )

    best = occurrences[0]

    return (
        best["display_name"],
        best["latitude"],
        best["longitude"],
    )