import re
from typing import Optional

from app.models.role import HazardType


# ============================================================
# HAZARD KEYWORDS
# ============================================================
#
# CoastalEye supported hazards:
#
# CYCLONE
# HIGH_WAVE
# COASTAL_FLOOD
# STORM_SURGE
# TSUNAMI
# EROSION
# HIGH_TIDE
# ROUGH_SEA
# OIL_SPILL
# FLOATING_DEBRIS
# STRONG_WINDS
#
# The classifier checks these keywords together with context.
# ============================================================

HAZARD_KEYWORDS = {
    HazardType.CYCLONE: [
        "cyclone",
        "cyclones",
        "cyclonic",
        "hurricane",
        "hurricanes",
        "typhoon",
        "typhoons",
        "tropical storm",
        "tropical cyclone",
        "tropical depression",
        "deep depression",
        "depression",
        "gale",
        "gales",
        "landfall",
        "post-tropical cyclone",
    ],

    HazardType.HIGH_WAVE: [
        "high wave",
        "high waves",
        "huge wave",
        "huge waves",
        "giant wave",
        "giant waves",
        "large wave",
        "large waves",
        "massive wave",
        "massive waves",
        "monster wave",
        "monster waves",
        "dangerous waves",
        "dangerous wave",
        "wave height",
        "wave heights",
        "abnormally high waves",
    ],

    HazardType.COASTAL_FLOOD: [
        "coastal flood",
        "coastal flooding",
        "coastal floods",
        "coastal inundation",
        "flood",
        "flooding",
        "floods",
        "flash flood",
        "flash flooding",
        "inundation",
        "inundated",
        "waterlogged",
        "waterlogging",
        "submerged",
        "submergence",
        "sea water intrusion",
        "seawater intrusion",
        "high tide flooding",
    ],

    HazardType.STORM_SURGE: [
        "storm surge",
        "storm-driven surge",
        "storm driven surge",
        "tidal surge",
        "surge flooding",
        "surge warning",
        "storm surge warning",
        "surging seawater",
    ],

    HazardType.TSUNAMI: [
        "tsunami",
        "tsunamis",
        "tsunami warning",
        "tsunami alert",
        "tsunami threat",
        "tsunami advisory",
        "seismic sea wave",
        "underwater earthquake",
        "sea wave caused by earthquake",
    ],

    HazardType.EROSION: [
        "coastal erosion",
        "coastline erosion",
        "coast erosion",
        "beach erosion",
        "shore erosion",
        "shoreline erosion",
        "erosion of coastline",
        "erosion of beach",
        "eroding coastline",
        "eroding beach",
        "shoreline retreat",
        "coastal retreat",
        "embankment erosion",
        "embankment breach",
    ],

    HazardType.HIGH_TIDE: [
        "high tide",
        "high tides",
        "king tide",
        "king tides",
        "exceptionally high tide",
        "extremely high tide",
        "unusually high tide",
        "tide above normal",
        "tides above normal",
        "high tidal level",
        "high tidal levels",
    ],

    HazardType.ROUGH_SEA: [
        "rough sea",
        "rough seas",
        "rough ocean",
        "rough water",
        "rough waters",
        "choppy sea",
        "choppy seas",
        "choppy water",
        "choppy waters",
        "heavy sea",
        "heavy seas",
        "turbulent sea",
        "turbulent seas",
        "agitated sea",
        "agitated seas",
        "unsafe sea conditions",
        "dangerous sea conditions",
    ],

    HazardType.OIL_SPILL: [
        "oil spill",
        "oil spill detected",
        "oil leakage",
        "oil leak",
        "oil leaked",
        "crude oil spill",
        "petroleum spill",
        "fuel spill",
        "fuel leakage",
        "marine oil spill",
        "oil pollution",
        "oil slick",
        "oil slick detected",
        "oil contamination",
    ],

    HazardType.FLOATING_DEBRIS: [
        "floating debris",
        "marine debris",
        "sea debris",
        "ocean debris",
        "debris in sea",
        "debris in ocean",
        "floating waste",
        "floating garbage",
        "floating trash",
        "debris field",
        "debris washed ashore",
        "debris washing ashore",
        "plastic waste in ocean",
        "plastic debris",
    ],

    HazardType.STRONG_WINDS: [
        "strong winds",
        "strong wind",
        "powerful winds",
        "powerful wind",
        "damaging winds",
        "damaging wind",
        "high winds",
        "high wind",
        "severe winds",
        "severe wind",
        "gale force winds",
        "gale-force winds",
        "gusty winds",
        "extreme wind",
        "extreme winds",
        "wind warning",
        "wind alert",
        "dangerous winds",
    ],
}


# ============================================================
# FALSE POSITIVE PHRASES
# ============================================================

FALSE_POSITIVE_PHRASES = {
    HazardType.CYCLONE: [
        "cyclone of the druids",
        "cyclone song",
        "cyclone music",
        "cyclone lyrics",
        "cyclone game",
        "cyclone band",
        "cyclone movie",
        "cyclone character",
        "cyclone theme song",
        "cyclone soundtrack",
        "piercing cyclone",
    ],

    HazardType.HIGH_WAVE: [
        "high wave physics",
        "high wave theory",
        "high wave equation",
        "high wave simulation",
    ],

    HazardType.COASTAL_FLOOD: [
        "flood of information",
        "flood of data",
        "flood of messages",
        "flood of emails",
        "flood of traffic",
        "flood of users",
        "flood of visitors",
    ],

    HazardType.STORM_SURGE: [
        "storm surge pricing",
        "storm surge game",
        "storm surge movie",
    ],

    HazardType.TSUNAMI: [
        "tsunami game",
        "tsunami movie",
        "tsunami song",
        "tsunami music",
        "tsunami character",
    ],

    HazardType.EROSION: [
        "soil erosion experiment",
        "soil erosion study",
        "soil erosion research",
        "tooth erosion",
        "dental erosion",
        "data erosion",
        "memory erosion",
    ],

    HazardType.HIGH_TIDE: [
        "high tide restaurant",
        "high tide hotel",
        "high tide music",
        "high tide band",
        "high tide game",
        "high tide movie",
    ],

    HazardType.ROUGH_SEA: [
        "rough sea metaphor",
        "rough seas metaphor",
        "rough sea poem",
        "rough seas poem",
        "rough sea song",
    ],

    HazardType.OIL_SPILL: [
        "oil spill simulator",
        "oil spill simulation",
        "oil spill game",
        "oil spill research paper",
    ],

    HazardType.FLOATING_DEBRIS: [
        "floating debris simulation",
        "floating debris model",
        "floating debris research",
    ],

    HazardType.STRONG_WINDS: [
        "strong winds music",
        "strong winds song",
        "strong winds band",
        "strong winds movie",
        "strong winds game",
    ],
}


# ============================================================
# NON-ACTIVE / INFORMATIONAL CONTEXT
# ============================================================

NON_ACTIVE_CONTEXTS = [
    "historical",
    "history of",
    "history",
    "study of",
    "study on",
    "research on",
    "research about",
    "research into",
    "research paper",
    "academic paper",
    "academic study",
    "journal article",
    "scientific paper",
    "published study",
    "case study",
    "thesis",
    "dissertation",
    "experiment",
    "simulation",
    "simulated",
    "dataset",
    "data analysis",
    "how does",
    "how do",
    "how is",
    "what is",
    "what are",
    "explained",
    "explanation",
    "tutorial",
    "educational",
    "lesson",
    "textbook",
    "documentary",
    "past event",
    "past events",
    "previous event",
    "previous events",
    "years ago",
    "last year",
    "last year's",
]


# ============================================================
# ACTIVE HAZARD CONTEXT
# ============================================================

ACTIVE_HAZARD_CONTEXTS = [
    "warning",
    "warnings",
    "alert",
    "alerts",
    "advisory",
    "advisories",
    "threat",
    "threatening",
    "danger",
    "dangerous",
    "emergency",
    "evacuate",
    "evacuation",
    "shelter",
    "rescue",
    "damage",
    "damaged",
    "destroyed",
    "destruction",
    "impact",
    "impacts",
    "affected",
    "affecting",
    "reported",
    "reports",
    "reported near",
    "observed",
    "detected",
    "approaching",
    "approaches",
    "approached",
    "moving toward",
    "moving towards",
    "headed toward",
    "headed towards",
    "making landfall",
    "made landfall",
    "landfall",
    "forecast",
    "forecasted",
    "forecasting",
    "expected",
    "expected to",
    "issued",
    "issued for",
    "under warning",
    "under alert",
    "currently",
    "currently affecting",
    "ongoing",
    "live update",
    "latest update",
    "latest warning",
]


# ============================================================
# HAZARD-SPECIFIC ACTIVE CONTEXT
# ============================================================

HAZARD_ACTIVE_CONTEXTS = {

    HazardType.CYCLONE: [
        "cyclone warning",
        "cyclone alert",
        "cyclone advisory",
        "cyclone approaching",
        "cyclone making landfall",
        "cyclone made landfall",
        "cyclone threat",
        "cyclone affecting",
        "cyclone impacts",
        "cyclone damage",
        "tropical storm warning",
        "hurricane warning",
        "typhoon warning",
        "landfall expected",
    ],

    HazardType.HIGH_WAVE: [
        "high wave warning",
        "high waves warning",
        "dangerous waves",
        "high waves reported",
        "waves reported",
        "wave height warning",
        "wave heights increasing",
        "large waves reported",
        "huge waves reported",
    ],

    HazardType.COASTAL_FLOOD: [
        "coastal flood warning",
        "coastal flooding warning",
        "flood warning",
        "flood alert",
        "flooding reported",
        "flooded",
        "flooding in",
        "flooding near",
        "flood water",
        "water entered",
        "roads flooded",
        "coast flooded",
    ],

    HazardType.STORM_SURGE: [
        "storm surge warning",
        "storm surge alert",
        "storm surge expected",
        "storm surge reported",
        "storm surge affecting",
        "surge flooding",
    ],

    HazardType.TSUNAMI: [
        "tsunami warning",
        "tsunami alert",
        "tsunami advisory",
        "tsunami threat",
        "tsunami detected",
        "tsunami expected",
        "tsunami waves",
    ],

    HazardType.EROSION: [
        "coastal erosion reported",
        "coastal erosion observed",
        "beach erosion reported",
        "shore erosion reported",
        "shoreline erosion",
        "coastline eroding",
        "beach is eroding",
        "erosion damage",
        "erosion threatening",
    ],

    HazardType.HIGH_TIDE: [
        "high tide warning",
        "high tide alert",
        "high tide flooding",
        "king tide warning",
        "king tide flooding",
        "tide above normal",
        "tide levels rising",
    ],

    HazardType.ROUGH_SEA: [
        "rough sea warning",
        "rough seas warning",
        "rough sea conditions",
        "rough seas reported",
        "dangerous sea conditions",
        "choppy seas reported",
        "choppy water reported",
    ],

    HazardType.OIL_SPILL: [
        "oil spill detected",
        "oil spill reported",
        "oil spill warning",
        "oil leak detected",
        "oil leak reported",
        "oil slick detected",
        "oil slick reported",
        "fuel spill reported",
        "marine pollution reported",
    ],

    HazardType.FLOATING_DEBRIS: [
        "floating debris reported",
        "floating debris detected",
        "marine debris reported",
        "sea debris reported",
        "ocean debris reported",
        "debris washed ashore",
        "debris washing ashore",
        "floating waste reported",
        "floating garbage reported",
    ],

    HazardType.STRONG_WINDS: [
        "strong wind warning",
        "strong winds warning",
        "high wind warning",
        "wind warning",
        "wind alert",
        "damaging winds reported",
        "strong winds reported",
        "high winds reported",
        "dangerous winds reported",
    ],
}


# ============================================================
# REGEX HELPERS
# ============================================================

def _contains_keyword(
    text: str,
    keyword: str,
) -> bool:
    """
    Check whether a keyword/phrase appears as a complete
    word/phrase rather than as part of another word.
    """

    pattern = (
        r"(?<![A-Za-z])"
        + re.escape(keyword.lower())
        + r"(?![A-Za-z])"
    )

    return re.search(
        pattern,
        text,
        re.IGNORECASE,
    ) is not None


def _has_any_phrase(
    text: str,
    phrases: list[str],
) -> bool:

    for phrase in phrases:

        if _contains_keyword(
            text,
            phrase,
        ):
            return True

    return False


def _find_matching_hazard_keywords(
    text: str,
    keywords: list[str],
) -> list[str]:

    matches = []

    for keyword in keywords:

        if _contains_keyword(
            text,
            keyword,
        ):
            matches.append(keyword)

    return matches


# ============================================================
# YEAR / HISTORICAL DETECTION
# ============================================================

def _contains_historical_year(
    text: str,
) -> bool:

    years = re.findall(
        r"\b(19\d{2}|20\d{2})\b",
        text,
    )

    for year_text in years:

        year = int(year_text)

        # Treat years before the current year as historical
        # references.
        if year < 2026:
            return True

    return False


# ============================================================
# CONTEXT DETECTION
# ============================================================

def _has_non_active_context(
    text: str,
) -> bool:

    return _has_any_phrase(
        text,
        NON_ACTIVE_CONTEXTS,
    )


def _has_active_hazard_context(
    text: str,
) -> bool:

    return _has_any_phrase(
        text,
        ACTIVE_HAZARD_CONTEXTS,
    )


def _has_hazard_specific_active_context(
    text: str,
    hazard_type: HazardType,
) -> bool:

    phrases = HAZARD_ACTIVE_CONTEXTS.get(
        hazard_type,
        [],
    )

    return _has_any_phrase(
        text,
        phrases,
    )


# ============================================================
# FALSE POSITIVE DETECTION
# ============================================================

def _is_false_positive(
    text: str,
    hazard_type: HazardType,
) -> bool:

    phrases = FALSE_POSITIVE_PHRASES.get(
        hazard_type,
        [],
    )

    return _has_any_phrase(
        text,
        phrases,
    )


# ============================================================
# GENERIC INFORMATIONAL QUESTION DETECTION
# ============================================================

def _is_informational_question(
    text: str,
) -> bool:

    question_patterns = [
        r"\bhow\s+(does|do|is|are|can)\b",
        r"\bwhat\s+(is|are|causes|caused)\b",
        r"\bwhy\s+(does|do|is|are)\b",
        r"\bwhen\s+(does|do|is|are)\b",
        r"\bwhat\s+happens\b",
        r"\bhow\s+to\b",
    ]

    for pattern in question_patterns:

        if re.search(
            pattern,
            text,
            re.IGNORECASE,
        ):
            return True

    return False


# ============================================================
# SPECIAL: CURRENT ADVISORY / REPORT
# ============================================================

def _is_current_report(
    text: str,
    hazard_type: HazardType,
) -> bool:

    if _has_hazard_specific_active_context(
        text,
        hazard_type,
    ):
        return True

    if _has_active_hazard_context(text):
        return True

    # Short official advisory messages such as:
    #
    # "Fay Public Advisory"
    # "Fay forecast to become a post-tropical cyclone"
    #
    # may not contain "warning", but "forecast" is enough.
    if _contains_keyword(
        text,
        "forecast",
    ):
        return True

    if _contains_keyword(
        text,
        "advisory",
    ):
        return True

    if _contains_keyword(
        text,
        "warning",
    ):
        return True

    if _contains_keyword(
        text,
        "alert",
    ):
        return True

    if _contains_keyword(
        text,
        "reported",
    ):
        return True

    if _contains_keyword(
        text,
        "detected",
    ):
        return True

    if _contains_keyword(
        text,
        "observed",
    ):
        return True

    return False


# ============================================================
# MAIN CLASSIFIER
# ============================================================

def classify_hazard_text(
    text: str,
) -> Optional[HazardType]:

    if not text:
        return None

    # --------------------------------------------------------
    # Normalize whitespace
    # --------------------------------------------------------

    clean_text = " ".join(
        text.lower().split()
    )

    # --------------------------------------------------------
    # Empty text
    # --------------------------------------------------------

    if not clean_text:
        return None

    # --------------------------------------------------------
    # Try every hazard type
    # --------------------------------------------------------

    detected_candidates = []

    for hazard_type, keywords in HAZARD_KEYWORDS.items():

        matching_keywords = _find_matching_hazard_keywords(
            clean_text,
            keywords,
        )

        if not matching_keywords:
            continue

        detected_candidates.append(
            (
                hazard_type,
                matching_keywords,
            )
        )

    # No hazard keyword found
    if not detected_candidates:
        return None

    # --------------------------------------------------------
    # Evaluate candidates
    # --------------------------------------------------------

    valid_candidates = []

    for hazard_type, matching_keywords in detected_candidates:

        # ----------------------------------------------------
        # False positive
        # ----------------------------------------------------

        if _is_false_positive(
            clean_text,
            hazard_type,
        ):
            continue

        # ----------------------------------------------------
        # Historical year
        # ----------------------------------------------------

        if _contains_historical_year(
            clean_text
        ):
            continue

        # ----------------------------------------------------
        # Historical / academic / research context
        # ----------------------------------------------------

        if _has_non_active_context(
            clean_text
        ):
            continue

        # ----------------------------------------------------
        # Educational question
        # ----------------------------------------------------

        if _is_informational_question(
            clean_text
        ):
            continue

        # ----------------------------------------------------
        # Generic current report
        # ----------------------------------------------------

        current_report = _is_current_report(
            clean_text,
            hazard_type,
        )

        # ----------------------------------------------------
        # Store candidate
        # ----------------------------------------------------

        valid_candidates.append(
            (
                hazard_type,
                matching_keywords,
                current_report,
            )
        )

    # --------------------------------------------------------
    # Nothing valid remains
    # --------------------------------------------------------

    if not valid_candidates:
        return None

    # ========================================================
    # SPECIFIC HAZARD PRIORITY
    # ========================================================
    #
    # Some phrases can match multiple hazards.
    #
    # Example:
    # "King tide flooding in Mumbai"
    #
    # matches:
    #   HIGH_TIDE
    #   COASTAL_FLOOD
    #
    # When a specific hazard phrase is explicitly present,
    # prefer that specific hazard.
    # ========================================================

    SPECIFIC_HAZARD_PHRASES = {
        HazardType.STORM_SURGE: [
            "storm surge",
            "tidal surge",
        ],

        HazardType.TSUNAMI: [
            "tsunami",
            "tsunami warning",
            "tsunami alert",
        ],

        HazardType.OIL_SPILL: [
            "oil spill",
            "oil leak",
            "oil slick",
        ],

        HazardType.FLOATING_DEBRIS: [
            "floating debris",
            "marine debris",
            "sea debris",
        ],

        HazardType.HIGH_TIDE: [
            "high tide",
            "king tide",
            "king tides",
        ],

        HazardType.HIGH_WAVE: [
            "high waves",
            "heavy waves",
            "huge waves",
            "giant waves",
            "large waves",
            "massive waves",
            "dangerous waves",
        ],

        HazardType.ROUGH_SEA: [
            "rough sea",
            "rough seas",
            "rough sea conditions",
            "rough ocean",
            "rough water",
            "rough waters",
            "choppy sea",
            "choppy seas",
            "choppy water",
            "choppy waters",
            "heavy sea",
            "heavy seas",
            "turbulent sea",
            "turbulent seas",
            "agitated sea",
            "agitated seas",
            "unsafe sea conditions",
            "dangerous sea conditions",
            "very rough sea",
            "very rough seas",
            "very rough sea conditions",
            "sea state rough",
            "sea state: rough",
            "sea state very rough",
            "sea state: very rough",
        ],
    }

    # --------------------------------------------------------
    # PRIMARY CYCLONE PRIORITY
    # --------------------------------------------------------
    # If a clear cyclone warning/report is present, treat
    # CYCLONE as the primary hazard even when secondary effects
    # such as high waves or strong winds are also mentioned.
    # --------------------------------------------------------

    if HazardType.CYCLONE in {
        hazard_type
        for hazard_type, _, _ in valid_candidates
    }:
        cyclone_priority_phrases = [
            "cyclone warning",
            "cyclone alert",
            "cyclone advisory",
            "severe cyclone",
            "tropical cyclone",
            "cyclone approaching",
            "cyclone landfall",
        ]

        if _has_any_phrase(
            clean_text,
            cyclone_priority_phrases,
        ):
            return HazardType.CYCLONE

    # --------------------------------------------------------
    # ROUGH SEA PRIORITY
    # --------------------------------------------------------
    # If explicit rough/choppy sea wording is present,
    # prefer ROUGH_SEA over a secondary wave-related match.
    # --------------------------------------------------------

    if _has_any_phrase(
        clean_text,
        [
            "rough sea",
            "rough seas",
            "rough sea conditions",
            "rough ocean",
            "rough water",
            "rough waters",
            "choppy sea",
            "choppy seas",
            "choppy water",
            "choppy waters",
            "very rough sea",
            "very rough seas",
            "very rough sea conditions",
            "sea state rough",
            "sea state: rough",
            "sea state very rough",
            "sea state: very rough",
        ],
    ):
        if HazardType.ROUGH_SEA in {
            hazard_type
            for hazard_type, _, _ in valid_candidates
        }:
            return HazardType.ROUGH_SEA

    # --------------------------------------------------------
    # SPECIFIC HAZARD PHRASES
    # --------------------------------------------------------

    for specific_hazard, phrases in SPECIFIC_HAZARD_PHRASES.items():
        if _has_any_phrase(clean_text, phrases):
            return specific_hazard

    # --------------------------------------------------------
    # PRIORITY / CONFIDENCE LOGIC
    # --------------------------------------------------------

    scored_candidates = []

    for (
        hazard_type,
        matching_keywords,
        current_report,
    ) in valid_candidates:

        score = 0

        # Multiple matching keywords increase confidence.
        score += len(matching_keywords) * 2

        # Hazard-specific active phrase.
        if _has_hazard_specific_active_context(
            clean_text,
            hazard_type,
        ):
            score += 10

        # Generic active context.
        if current_report:
            score += 5

        # Official warning/advisory.
        if (
            _contains_keyword(clean_text, "warning")
            or _contains_keyword(clean_text, "advisory")
            or _contains_keyword(clean_text, "alert")
        ):
            score += 5

        scored_candidates.append(
            (
                score,
                hazard_type,
            )
        )

    # Highest score first.
    scored_candidates.sort(
        key=lambda item: item[0],
        reverse=True,
    )

    return scored_candidates[0][1]


def score_hazard_relevance(
    text: str,
    hazard_type: Optional[HazardType],
) -> float:
    """Return a rule-based evidence score; this is not a probability."""
    if not text or hazard_type is None:
        return 0.0

    clean_text = " ".join(text.lower().split())
    matching_keywords = _find_matching_hazard_keywords(
        clean_text,
        HAZARD_KEYWORDS[hazard_type],
    )
    if not matching_keywords:
        return 0.0

    score = len(matching_keywords) * 2
    if _has_hazard_specific_active_context(clean_text, hazard_type):
        score += 10
    if _is_current_report(clean_text, hazard_type):
        score += 5
    if any(
        _contains_keyword(clean_text, keyword)
        for keyword in ("warning", "advisory", "alert")
    ):
        score += 5

    return round(min(score / 20, 1.0), 3)