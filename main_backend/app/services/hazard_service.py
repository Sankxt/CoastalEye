from typing import Dict, Any, List, Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.report_repository import ReportRepository
from app.models.role import ReportStatus, HazardType
from app.utils.geo import point_to_geojson_feature, to_geojson_feature_collection

class HazardService:
    def __init__(self, session: AsyncSession):
        self.report_repo = ReportRepository(session)

    async def get_live_hazard_geojson(
        self, 
        hazard_type: Optional[HazardType] = None
    ) -> Dict[str, Any]:
        """Generate GeoJSON FeatureCollection of verified active hazards for the live map."""
        reports = await self.report_repo.list_reports(
            status=ReportStatus.VERIFIED,
            hazard_type=hazard_type,
            limit=500
        )
        
        features = []
        for r in reports:
            properties = {
                "id": r.id,
                "hazard_type": r.hazard_type.value,
                "severity": r.severity.value,
                "description": r.description,
                "location_name": r.location_name,
                "ai_confidence_score": r.ai_confidence_score,
                "crowd_confidence_score": r.crowd_confidence_score,
                "created_at": r.created_at.isoformat()
            }
            features.append(point_to_geojson_feature(r.latitude, r.longitude, properties))
        
        return to_geojson_feature_collection(features)

    async def get_nearby_hazards(
        self, 
        lat: float, 
        lon: float, 
        radius_km: float = 50.0
    ) -> List[Dict[str, Any]]:
        """Find verified nearby hazards with distance in km."""
        results = await self.report_repo.find_nearby(lat, lon, radius_km, status=ReportStatus.VERIFIED)
        output = []
        for report, dist_km in results:
            output.append({
                "report": report,
                "distance_km": dist_km
            })
        return output
