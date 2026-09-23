from enum import Enum

class UserRole(str, Enum):
    SUPER_ADMIN = "SUPER_ADMIN"
    ADMIN = "ADMIN"
    MODERATOR = "MODERATOR"
    AUTHORITY = "AUTHORITY"
    CITIZEN = "CITIZEN"
    FISHERMAN = "FISHERMAN"
    VOLUNTEER = "VOLUNTEER"

class HazardType(str, Enum):
    CYCLONE = "CYCLONE"
    COASTAL_FLOOD = "COASTAL_FLOOD"
    HIGH_WAVE = "HIGH_WAVE"

    # Citizen reporting hazard types
    HIGH_TIDE = "HIGH_TIDE"
    ROUGH_SEA = "ROUGH_SEA"
    OIL_SPILL = "OIL_SPILL"
    FLOATING_DEBRIS = "FLOATING_DEBRIS"
    STRONG_WINDS = "STRONG_WINDS"

    # Existing hazard types
    STORM_SURGE = "STORM_SURGE"
    TSUNAMI = "TSUNAMI"
    EROSION = "EROSION"
    OTHER = "OTHER"

class SeverityLevel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    EXTREME = "EXTREME"

class ReportStatus(str, Enum):
    PENDING = "PENDING"
    AI_PROCESSING = "AI_PROCESSING"
    VERIFIED = "VERIFIED"
    NEEDS_HUMAN_REVIEW = "NEEDS_HUMAN_REVIEW"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"

class RiskLevel(str, Enum):
    LOW = "LOW"
    MODERATE = "MODERATE"
    HIGH = "HIGH"
    EXTREME = "EXTREME"
