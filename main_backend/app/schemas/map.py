from datetime import date, datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel

from app.models.role import HazardType, ReportStatus, RiskLevel, SeverityLevel


class MapReportRead(BaseModel):
    id: int
    report_number: str
    title: Optional[str]
    hazard_type: HazardType
    severity: SeverityLevel
    latitude: float
    longitude: float
    location_name: Optional[str]
    status: ReportStatus
    created_at: datetime
    description: Optional[str]
    ai_confidence_score: Optional[float]
    can_view_details: bool


class MapIncidentRead(BaseModel):
    id: int
    title: str
    hazard_type: HazardType
    severity: SeverityLevel
    latitude: float
    longitude: float
    location_name: Optional[str]
    status: str
    description: Optional[str]
    confidence_score: Optional[float]
    source_count: int
    created_at: datetime
    last_updated: datetime


class MapPredictionRead(BaseModel):
    id: int
    hazard_type: HazardType
    latitude: float
    longitude: float
    location_name: Optional[str]
    probability: float
    risk_level: RiskLevel
    composite_risk_score: Optional[float]
    overall_risk_level: Optional[RiskLevel]
    model_name: str
    model_version: str
    timestamp: datetime
    data_source: Optional[str]
    weather_observation_timestamp: Optional[str]
    ocean_observation_timestamp: Optional[str]
    used_fallback_inputs: List[str]
    limitations: List[str]
    explanation: Dict[str, Any]


class MapWeatherRead(BaseModel):
    id: int
    latitude: float
    longitude: float
    location_name: Optional[str]
    timestamp: datetime
    source: str
    temperature: Optional[float]
    humidity: Optional[float]
    pressure: Optional[float]
    wind_speed: Optional[float]
    wind_direction: Optional[float]
    rainfall: Optional[float]
    wave_height: Optional[float]
    wave_period: Optional[float]
    tide_level: Optional[float]


class MapAlertRead(BaseModel):
    id: int
    title: str
    description: str
    hazard_type: HazardType
    severity: SeverityLevel
    center_latitude: float
    center_longitude: float
    radius_km: float
    target_region_name: Optional[str]
    issuer_role: str
    created_at: datetime
    expires_at: Optional[datetime]


class MapCheckpointRead(BaseModel):
    name: str
    latitude: float
    longitude: float
    source: str


class MapLayersRead(BaseModel):
    generated_at: datetime
    reports: List[MapReportRead]
    incidents: List[MapIncidentRead]
    predictions: List[MapPredictionRead]
    weather_observations: List[MapWeatherRead]
    alerts: List[MapAlertRead]
    checkpoints: List[MapCheckpointRead]


class MapHazardTrendDay(BaseModel):
    date: date
    coastal_flood_reports: int
    high_wave_reports: int
    cyclone_reports: int
    coastal_erosion_reports: int
    verified_incidents: int


class MapRiskDistribution(BaseModel):
    low: int
    medium: int
    high: int
    total: int


class MapHazardDistributionItem(BaseModel):
    hazard_type: HazardType
    count: int


class MapAnalyticsStatistics(BaseModel):
    total_reports: int
    verified_incidents: int
    pending_reports: int
    flagged_reports: Optional[int]
    active_alerts: int


class MapAnalyticsActivity(BaseModel):
    id: str
    source_type: Literal["report", "incident"]
    hazard_type: HazardType
    location_name: Optional[str]
    occurred_at: datetime
    verification_status: str
    severity: Optional[SeverityLevel]


class MapAnalyticsRead(BaseModel):
    generated_at: datetime
    range_start: datetime
    range_end: datetime
    trends: List[MapHazardTrendDay]
    risk_distribution: MapRiskDistribution
    hazard_distribution: List[MapHazardDistributionItem]
    statistics: MapAnalyticsStatistics
    recent_activity: List[MapAnalyticsActivity]
    flagged_reports_available: bool
