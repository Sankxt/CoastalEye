from pydantic import BaseModel, Field, field_validator, model_validator
from typing import Optional, List, Any
from datetime import datetime
from app.models.role import HazardType, SeverityLevel, ReportStatus
from app.utils.geo import haversine_distance_km

# Keep these checks local so citizen coordinates are not sent to a third party.
KNOWN_LOCATION_AREAS = {
    "pune": ((18.5204, 73.8567), 40.0),
    "mumbai": ((19.0760, 72.8777), 50.0),
    "bombay": ((19.0760, 72.8777), 50.0),
}

class ReportMediaRead(BaseModel):
    id: int
    media_url: str
    media_type: str
    mime_type: str = ""
    file_size: int = 0
    original_filename: str = ""
    is_duplicate: bool
    created_at: datetime

    class Config:
        from_attributes = True

class ReportCreate(BaseModel):
    hazard_type: HazardType
    severity: Optional[SeverityLevel] = SeverityLevel.MEDIUM
    title: str = Field(..., min_length=3, max_length=160)
    description: str = Field(..., min_length=10, max_length=5000)
    incident_datetime: Optional[datetime] = None
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    location_name: Optional[str] = None
    location_accuracy: Optional[float] = Field(default=None, ge=0.0, le=100000.0)

    @field_validator("title")
    @classmethod
    def validate_title(cls, value):
        value = value.strip()
        if len(value) < 3:
            raise ValueError("Incident title must contain at least 3 characters.")
        return value

    @field_validator("description")
    @classmethod
    def validate_description(cls, value):
        value = value.strip()
        if len(value) < 10:
            raise ValueError("Incident description must contain at least 10 characters.")
        return value

    @field_validator("incident_datetime")
    @classmethod
    def validate_incident_datetime(cls, value):
        if value is not None:
            now = datetime.now(tz=value.tzinfo) if value.tzinfo else datetime.now()
            if value > now:
                raise ValueError("Incident date and time cannot be in the future.")
        return value

    @model_validator(mode="after")
    def validate_known_location_matches_coordinates(self):
        if not self.location_name:
            return self

        known_area = next(
            (
                KNOWN_LOCATION_AREAS[token]
                for token in self.location_name.casefold().replace(",", " ").split()
                if token in KNOWN_LOCATION_AREAS
            ),
            None,
        )
        if known_area is None:
            return self

        (known_latitude, known_longitude), radius_km = known_area
        distance_km = haversine_distance_km(
            self.latitude,
            self.longitude,
            known_latitude,
            known_longitude,
        )
        if distance_km > radius_km:
            raise ValueError(
                f"The location name '{self.location_name}' does not match the GPS coordinates. "
                "Check the selected location or update the coordinates."
            )
        return self

class ReportUpdate(BaseModel):
    title: Optional[str] = Field(default=None, min_length=3, max_length=160)
    description: Optional[str] = Field(default=None, min_length=10, max_length=5000)
    incident_datetime: Optional[datetime] = None
    location_name: Optional[str] = Field(default=None, max_length=255)
    location_accuracy: Optional[float] = Field(default=None, ge=0.0, le=100000.0)

class ReportRead(BaseModel):
    id: int
    report_number: str = ""
    user_id: int
    title: str = ""
    hazard_type: HazardType
    severity: SeverityLevel
    description: str
    latitude: float
    longitude: float
    location_name: Optional[str]
    location_accuracy: Optional[float] = None
    incident_datetime: Optional[datetime] = None
    status: ReportStatus
    ai_confidence_score: float
    crowd_confidence_score: float
    weather_validated: bool
    coins_rewarded: int = 0
    moderator_notes: Optional[str]
    created_at: datetime
    updated_at: datetime
    media: List[ReportMediaRead] = []
    verification_processing_status: Optional[str] = None
    verification_result: Optional[dict[str, Any]] = None

    class Config:
        from_attributes = True

class ReportVerificationUpdate(BaseModel):
    status: ReportStatus
    moderator_notes: Optional[str] = None

class ReportHistoryEvent(BaseModel):
    id: int
    action: str
    status: Optional[str] = None
    previous_status: Optional[str] = None
    created_at: datetime


class ReportVerificationRunRead(BaseModel):
    id: int
    report_id: int
    requested_by_user_id: Optional[int]
    attempt: int
    status: str
    model_name: str
    model_version: str
    result: Optional[dict[str, Any]] = None
    error_message: Optional[str] = None
    created_at: datetime
    completed_at: Optional[datetime] = None
