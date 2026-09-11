from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from app.models.role import HazardType, SeverityLevel

class NearbyHazardQuery(BaseModel):
    latitude: float = Field(..., ge=-90.0, le=90.0)
    longitude: float = Field(..., ge=-180.0, le=180.0)
    radius_km: float = Field(default=50.0, gt=0, le=1000.0)
    hazard_type: Optional[HazardType] = None
    min_severity: Optional[SeverityLevel] = None

class HazardGeoJSONFeature(BaseModel):
    type: str = "Feature"
    geometry: Dict[str, Any]
    properties: Dict[str, Any]

class HazardGeoJSONCollection(BaseModel):
    type: str = "FeatureCollection"
    features: List[HazardGeoJSONFeature]
