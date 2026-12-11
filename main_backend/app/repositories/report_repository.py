from datetime import datetime, timedelta
from math import cos, radians
from typing import Optional, List, Tuple
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, desc
from app.models.hazard_report import HazardReport
from app.models.report_media import ReportMedia
from app.models.role import HazardType, ReportStatus, SeverityLevel
from app.utils.time import ensure_utc, utc_now, utc_now_naive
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

    async def count_user_reports_between(
        self,
        user_id: int,
        start: datetime,
        end: datetime,
    ) -> int:
        statement = (
            select(func.count())
            .select_from(HazardReport)
            .where(
                HazardReport.user_id == user_id,
                HazardReport.created_at >= start,
                HazardReport.created_at < end,
            )
        )
        result = await self.session.execute(statement)
        return result.scalar_one()

    async def update(self, report: HazardReport) -> HazardReport:
        report.updated_at = utc_now_naive()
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

    async def get_media_by_id(self, media_id: int) -> Optional[ReportMedia]:
        statement = select(ReportMedia).where(ReportMedia.id == media_id)
        result = await self.session.execute(statement)
        return result.scalar_one_or_none()

    async def delete_media(self, media: ReportMedia) -> None:
        await self.session.delete(media)
        await self.session.commit()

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

    async def list_reports_for_review(
        self,
        skip: int = 0,
        limit: int = 100,
    ) -> List[HazardReport]:
        review_statuses = {
            ReportStatus.SUBMITTED,
            ReportStatus.PENDING,
            ReportStatus.PROCESSING,
            ReportStatus.AI_PROCESSING,
            ReportStatus.PENDING_VERIFICATION,
            ReportStatus.UNDER_REVIEW,
            ReportStatus.NEEDS_HUMAN_REVIEW,
        }
        statement = (
            select(HazardReport)
            .where(HazardReport.status.in_(review_statuses))
            .order_by(desc(HazardReport.created_at))
            .offset(skip)
            .limit(limit)
        )
        result = await self.session.execute(statement)
        return list(result.scalars().all())

    async def list_user_reports(
        self,
        user_id: int,
        skip: int = 0,
        limit: int = 100,
    ) -> List[HazardReport]:
        statement = (
            select(HazardReport)
            .where(HazardReport.user_id == user_id)
            .order_by(desc(HazardReport.created_at))
            .offset(skip)
            .limit(limit)
        )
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
        hours: int = 24,
        hazard_type: Optional[HazardType] = None,
    ) -> List[HazardReport]:
        """Find reports submitted within the last N hours in a radius."""
        now = utc_now_naive()
        latitude_delta = radius_km / 110.574
        longitude_scale = max(abs(cos(radians(lat))), 0.01)
        longitude_delta = min(
            180.0,
            radius_km / (111.320 * longitude_scale),
        )
        statement = select(HazardReport).where(
            HazardReport.created_at >= now - timedelta(hours=hours),
            HazardReport.created_at <= now,
            HazardReport.latitude.between(
                max(-90.0, lat - latitude_delta),
                min(90.0, lat + latitude_delta),
            ),
            HazardReport.longitude.between(
                max(-180.0, lon - longitude_delta),
                min(180.0, lon + longitude_delta),
            ),
        )
        if hazard_type is not None:
            statement = statement.where(
                HazardReport.hazard_type == hazard_type
            )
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
