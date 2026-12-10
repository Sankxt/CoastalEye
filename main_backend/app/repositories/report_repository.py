from typing import Optional, List, Tuple
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, desc
from app.models.hazard_report import HazardReport
from app.models.report_media import ReportMedia
from app.models.role import HazardType, ReportStatus, SeverityLevel
from app.utils.time import ensure_utc, utc_now
from app.utils.geo import haversine_distance_km

class ReportRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def get_by_id(self, report_id: int) -> Optional[HazardReport]:
        statement = select(HazardReport).where(HazardReport.id == report_id)
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def create(self, report: HazardReport) -> HazardReport:
        self.session.add(report)
        await self.session.commit()
        await self.session.refresh(report)
        return report

    async def update(self, report: HazardReport) -> HazardReport:
        report.updated_at = utc_now()
        self.session.add(report)
        await self.session.commit()
        await self.session.refresh(report)
        return report

    async def get_media_by_report_id(self, report_id: int) -> List[ReportMedia]:
        statement = select(ReportMedia).where(ReportMedia.report_id == report_id)
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def add_media(self, media: ReportMedia) -> ReportMedia:
        self.session.add(media)
        await self.session.commit()
        await self.session.refresh(media)
        return media

    async def list_reports(
        self, 
        status: Optional[ReportStatus] = None,
        hazard_type: Optional[HazardType] = None,
        skip: int = 0, 
        limit: int = 100
    ) -> List[HazardReport]:
        statement = select(HazardReport).order_by(desc(HazardReport.created_at))
        if status:
            statement = statement.where(HazardReport.status == status)
        if hazard_type:
            statement = statement.where(HazardReport.hazard_type == hazard_type)
        statement = statement.offset(skip).limit(limit)
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def find_nearby(
        self,
        lat: float,
        lon: float,
        radius_km: float = 50.0,
        status: Optional[ReportStatus] = ReportStatus.VERIFIED
    ) -> List[Tuple[HazardReport, float]]:
        """Find reports within a given radius in kilometers."""
        # Get active/verified reports from recent window
        statement = select(HazardReport)
        if status:
            statement = statement.where(HazardReport.status == status)
        
        result = await self.session.execute(statement)
        reports = result.scalars().all()
        
        nearby_reports = []
        for r in reports:
            dist = haversine_distance_km(lat, lon, r.latitude, r.longitude)
            if dist <= radius_km:
                nearby_reports.append((r, round(dist, 2)))
        
        # Sort by distance
        nearby_reports.sort(key=lambda x: x[1])
        return nearby_reports

    async def find_recent_in_area(
        self,
        lat: float,
        lon: float,
        radius_km: float = 10.0,
        hours: int = 24
    ) -> List[HazardReport]:
        """Find reports submitted within the last N hours in a radius."""
        statement = select(HazardReport)
        result = await self.session.execute(statement)
        reports = result.scalars().all()
        
        filtered = []
        now = utc_now()
        for r in reports:
            # Check time delta
            if (now - ensure_utc(r.created_at)).total_seconds() <= hours * 3600:
                dist = haversine_distance_km(lat, lon, r.latitude, r.longitude)
                if dist <= radius_km:
                    filtered.append(r)
        return filtered
