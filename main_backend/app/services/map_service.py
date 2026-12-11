import json
from datetime import date, datetime, time, timedelta
from json import JSONDecodeError
from typing import Any, Dict, List, Optional

from sqlalchemy import func, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, desc

from app.data_pipeline.weather_ingestion import COASTAL_CHECKPOINTS
from app.models.alert import Alert
from app.models.hazard_event import HazardEvent
from app.models.hazard_report import HazardReport
from app.models.prediction import PredictionRecord
from app.models.role import (
    HazardType,
    ReportStatus,
    RiskLevel,
    SeverityLevel,
    UserRole,
)
from app.models.user import User
from app.models.weather import WeatherData
from app.schemas.map import (
    MapAlertRead,
    MapAnalyticsActivity,
    MapAnalyticsRead,
    MapAnalyticsStatistics,
    MapCheckpointRead,
    MapHazardDistributionItem,
    MapHazardTrendDay,
    MapIncidentRead,
    MapLayersRead,
    MapPredictionRead,
    MapReportRead,
    MapRiskDistribution,
    MapWeatherRead,
)
from app.utils.time import ensure_utc, utc_now


class MapDataError(RuntimeError):
    pass


class MapService:
    MAX_LAYER_RESULTS = 100
    MAX_LATITUDE_SPAN = 60.0
    MAX_LONGITUDE_SPAN = 100.0
    PRIVILEGED_REPORT_ROLES = {
        UserRole.MODERATOR,
        UserRole.AUTHORITY,
        UserRole.ADMIN,
        UserRole.SUPER_ADMIN,
    }
    EVENT_REVIEW_ROLES = {
        UserRole.MODERATOR,
        UserRole.ADMIN,
        UserRole.SUPER_ADMIN,
    }
    ALERT_ISSUER_ROLES = {
        UserRole.AUTHORITY,
        UserRole.ADMIN,
        UserRole.SUPER_ADMIN,
    }
    PENDING_REPORT_STATUSES = {
        ReportStatus.SUBMITTED,
        ReportStatus.PENDING,
        ReportStatus.PROCESSING,
        ReportStatus.AI_PROCESSING,
        ReportStatus.PENDING_VERIFICATION,
        ReportStatus.UNDER_REVIEW,
        ReportStatus.NEEDS_HUMAN_REVIEW,
    }

    def __init__(self, session: AsyncSession):
        self.session = session

    @staticmethod
    def _naive_utc(value: Optional[datetime]) -> Optional[datetime]:
        if value is None:
            return None
        return ensure_utc(value).replace(tzinfo=None)

    def _apply_viewport(
        self,
        statement: Any,
        latitude_column: Any,
        longitude_column: Any,
        min_lat: float,
        max_lat: float,
        min_lon: float,
        max_lon: float,
    ) -> Any:
        # Coordinate ranges narrow the query using existing B-tree indexes;
        # PostgreSQL additionally applies an exact PostGIS viewport predicate.
        statement = statement.where(
            latitude_column.between(min_lat, max_lat),
            longitude_column.between(min_lon, max_lon),
        )
        if self.session.get_bind().dialect.name == "postgresql":
            point = func.ST_SetSRID(
                func.ST_MakePoint(longitude_column, latitude_column),
                4326,
            )
            envelope = func.ST_MakeEnvelope(
                min_lon,
                min_lat,
                max_lon,
                max_lat,
                4326,
            )
            statement = statement.where(func.ST_Intersects(point, envelope))
        return statement

    @staticmethod
    def _json_object(value: Optional[str], field_name: str) -> Dict[str, Any]:
        if not value:
            return {}
        try:
            decoded = json.loads(value)
        except JSONDecodeError as exc:
            raise MapDataError(
                f"Stored prediction {field_name} is invalid JSON"
            ) from exc
        if not isinstance(decoded, dict):
            raise MapDataError(
                f"Stored prediction {field_name} must be a JSON object"
            )
        return decoded

    async def get_layers(
        self,
        *,
        user: User,
        min_lat: float,
        max_lat: float,
        min_lon: float,
        max_lon: float,
        hazard_type: Optional[HazardType] = None,
        status: Optional[ReportStatus] = None,
        severity: Optional[SeverityLevel] = None,
        location_name: Optional[str] = None,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
        limit: int = 50,
    ) -> MapLayersRead:
        if user.id is None:
            raise ValueError("Authenticated user ID is unavailable")
        if min_lat >= max_lat or min_lon >= max_lon:
            raise ValueError("Minimum map bounds must be less than maximum bounds")
        if max_lat - min_lat > self.MAX_LATITUDE_SPAN:
            raise ValueError("Map viewport is too large; zoom in to continue")
        if max_lon - min_lon > self.MAX_LONGITUDE_SPAN:
            raise ValueError("Map viewport is too large; zoom in to continue")
        if limit < 1 or limit > self.MAX_LAYER_RESULTS:
            raise ValueError(
                f"Limit must be between 1 and {self.MAX_LAYER_RESULTS}"
            )
        if location_name is not None and len(location_name.strip()) > 100:
            raise ValueError("location_name must not exceed 100 characters")
        location_query = location_name.strip() if location_name else None
        escaped_location = (
            location_query.replace("\\", "\\\\")
            .replace("%", "\\%")
            .replace("_", "\\_")
            if location_query
            else None
        )
        location_pattern = f"%{escaped_location}%" if escaped_location else None

        start = self._naive_utc(start_date)
        end = self._naive_utc(end_date)
        if start is not None and end is not None and start > end:
            raise ValueError("start_date must not be after end_date")

        is_privileged_report_view = user.role in self.PRIVILEGED_REPORT_ROLES
        report_statement = select(HazardReport)
        if not is_privileged_report_view:
            report_statement = report_statement.where(
                or_(
                    HazardReport.status == ReportStatus.VERIFIED,
                    HazardReport.user_id == user.id,
                )
            )
        report_statement = self._apply_viewport(
            report_statement,
            HazardReport.latitude,
            HazardReport.longitude,
            min_lat,
            max_lat,
            min_lon,
            max_lon,
        )
        if hazard_type is not None:
            report_statement = report_statement.where(
                HazardReport.hazard_type == hazard_type
            )
        if status is not None:
            report_statement = report_statement.where(
                HazardReport.status == status
            )
        if severity is not None:
            report_statement = report_statement.where(
                HazardReport.severity == severity
            )
        if location_query:
            report_statement = report_statement.where(
                HazardReport.location_name.ilike(location_pattern, escape="\\")
            )
        if start is not None:
            report_statement = report_statement.where(
                HazardReport.created_at >= start
            )
        if end is not None:
            report_statement = report_statement.where(
                HazardReport.created_at <= end
            )
        report_statement = report_statement.order_by(
            desc(HazardReport.created_at)
        ).limit(limit)
        report_result = await self.session.execute(report_statement)
        reports = [
            MapReportRead(
                id=report.id,
                report_number=report.report_number,
                title=(
                    report.title
                    if is_privileged_report_view or report.user_id == user.id
                    else None
                ),
                hazard_type=report.hazard_type,
                severity=report.severity,
                latitude=report.latitude,
                longitude=report.longitude,
                location_name=report.location_name,
                status=report.status,
                created_at=report.created_at,
                description=(
                    report.description
                    if is_privileged_report_view or report.user_id == user.id
                    else None
                ),
                ai_confidence_score=(
                    report.ai_confidence_score
                    if is_privileged_report_view or report.user_id == user.id
                    else None
                ),
                can_view_details=(
                    is_privileged_report_view or report.user_id == user.id
                ),
            )
            for report in report_result.scalars().all()
        ]

        incident_statement = select(HazardEvent)
        if user.role not in self.EVENT_REVIEW_ROLES:
            incident_statement = incident_statement.where(
                HazardEvent.status == "VERIFIED"
            )
        incident_statement = self._apply_viewport(
            incident_statement,
            HazardEvent.latitude,
            HazardEvent.longitude,
            min_lat,
            max_lat,
            min_lon,
            max_lon,
        )
        if hazard_type is not None:
            incident_statement = incident_statement.where(
                HazardEvent.hazard_type == hazard_type
            )
        if status is not None:
            if status.value in {
                "UNDER_REVIEW",
                "VERIFIED",
                "REJECTED",
            }:
                incident_statement = incident_statement.where(
                    HazardEvent.status == status.value
                )
            else:
                incident_statement = incident_statement.where(
                    HazardEvent.id == -1
                )
        if severity is not None:
            incident_statement = incident_statement.where(
                HazardEvent.severity == severity
            )
        if location_query:
            incident_statement = incident_statement.where(
                HazardEvent.location_name.ilike(location_pattern, escape="\\")
            )
        if start is not None:
            incident_statement = incident_statement.where(
                HazardEvent.created_at >= start
            )
        if end is not None:
            incident_statement = incident_statement.where(
                HazardEvent.created_at <= end
            )
        incident_statement = incident_statement.order_by(
            desc(HazardEvent.last_updated)
        ).limit(limit)
        incident_result = await self.session.execute(incident_statement)
        incidents = [
            MapIncidentRead(
                id=event.id,
                title=event.title,
                hazard_type=event.hazard_type,
                severity=event.severity,
                latitude=event.latitude,
                longitude=event.longitude,
                location_name=event.location_name,
                status=event.status,
                description=(
                    event.description
                    if user.role in self.EVENT_REVIEW_ROLES
                    else None
                ),
                confidence_score=(
                    event.confidence_score
                    if user.role in self.EVENT_REVIEW_ROLES
                    else None
                ),
                source_count=event.source_count,
                created_at=event.created_at,
                last_updated=event.last_updated,
            )
            for event in incident_result.scalars().all()
        ]

        prediction_statement = select(PredictionRecord)
        prediction_statement = self._apply_viewport(
            prediction_statement,
            PredictionRecord.latitude,
            PredictionRecord.longitude,
            min_lat,
            max_lat,
            min_lon,
            max_lon,
        )
        if hazard_type is not None:
            prediction_statement = prediction_statement.where(
                PredictionRecord.hazard_type == hazard_type
            )
        if location_query:
            prediction_statement = prediction_statement.where(
                PredictionRecord.location_name.ilike(location_pattern, escape="\\")
            )
        if start is not None:
            prediction_statement = prediction_statement.where(
                PredictionRecord.timestamp >= start
            )
        if end is not None:
            prediction_statement = prediction_statement.where(
                PredictionRecord.timestamp <= end
            )
        prediction_statement = prediction_statement.order_by(
            desc(PredictionRecord.timestamp)
        ).limit(limit)
        prediction_result = await self.session.execute(prediction_statement)
        predictions: List[MapPredictionRead] = []
        for prediction in prediction_result.scalars().all():
            features = self._json_object(
                prediction.features_json,
                "features_json",
            )
            explanation = self._json_object(
                prediction.explanation_json,
                "explanation_json",
            )
            predictions.append(
                MapPredictionRead(
                    id=prediction.id,
                    hazard_type=prediction.hazard_type,
                    latitude=prediction.latitude,
                    longitude=prediction.longitude,
                    location_name=prediction.location_name,
                    probability=prediction.probability,
                    risk_level=prediction.risk_level,
                    composite_risk_score=features.get(
                        "composite_risk_score"
                    ),
                    overall_risk_level=features.get("overall_risk_level"),
                    model_name=prediction.model_name,
                    model_version=prediction.model_version,
                    timestamp=prediction.timestamp,
                    data_source=features.get("data_source"),
                    weather_observation_timestamp=features.get(
                        "weather_observation_timestamp"
                    ),
                    ocean_observation_timestamp=features.get(
                        "ocean_observation_timestamp"
                    ),
                    used_fallback_inputs=features.get(
                        "used_fallback_inputs",
                        [],
                    ),
                    limitations=features.get("limitations", []),
                    explanation=explanation,
                )
            )

        weather_statement = select(WeatherData)
        weather_statement = self._apply_viewport(
            weather_statement,
            WeatherData.latitude,
            WeatherData.longitude,
            min_lat,
            max_lat,
            min_lon,
            max_lon,
        )
        if location_query:
            weather_statement = weather_statement.where(
                WeatherData.location_name.ilike(location_pattern, escape="\\")
            )
        if start is not None:
            weather_statement = weather_statement.where(
                WeatherData.timestamp >= start
            )
        if end is not None:
            weather_statement = weather_statement.where(
                WeatherData.timestamp <= end
            )
        weather_statement = weather_statement.order_by(
            desc(WeatherData.timestamp)
        ).limit(limit)
        weather_result = await self.session.execute(weather_statement)
        weather_observations = [
            MapWeatherRead(
                id=observation.id,
                latitude=observation.latitude,
                longitude=observation.longitude,
                location_name=observation.location_name,
                timestamp=observation.timestamp,
                source="Source not recorded for this stored observation",
                temperature=observation.temperature,
                humidity=observation.humidity,
                pressure=observation.pressure,
                wind_speed=observation.wind_speed,
                wind_direction=observation.wind_direction,
                rainfall=observation.rainfall,
                wave_height=observation.wave_height,
                wave_period=observation.wave_period,
                tide_level=observation.tide_level,
            )
            for observation in weather_result.scalars().all()
        ]

        alert_statement = (
            select(Alert, User.role)
            .join(User, Alert.created_by_user_id == User.id)
            .where(
                Alert.is_active.is_(True),
                or_(Alert.expires_at.is_(None), Alert.expires_at > utc_now()),
                User.role.in_(self.ALERT_ISSUER_ROLES),
            )
        )
        alert_statement = self._apply_viewport(
            alert_statement,
            Alert.center_latitude,
            Alert.center_longitude,
            min_lat,
            max_lat,
            min_lon,
            max_lon,
        )
        if hazard_type is not None:
            alert_statement = alert_statement.where(
                Alert.hazard_type == hazard_type
            )
        if location_query:
            alert_statement = alert_statement.where(
                Alert.target_region_name.ilike(location_pattern, escape="\\")
            )
        if severity is not None:
            alert_statement = alert_statement.where(Alert.severity == severity)
        if start is not None:
            alert_statement = alert_statement.where(Alert.created_at >= start)
        if end is not None:
            alert_statement = alert_statement.where(Alert.created_at <= end)
        alert_statement = alert_statement.order_by(
            desc(Alert.created_at)
        ).limit(limit)
        alert_result = await self.session.execute(alert_statement)
        alerts = [
            MapAlertRead(
                id=alert.id,
                title=alert.title,
                description=alert.description,
                hazard_type=alert.hazard_type,
                severity=alert.severity,
                center_latitude=alert.center_latitude,
                center_longitude=alert.center_longitude,
                radius_km=alert.radius_km,
                target_region_name=alert.target_region_name,
                issuer_role=role.value,
                created_at=alert.created_at,
                expires_at=alert.expires_at,
            )
            for alert, role in alert_result.all()
        ]

        checkpoints = [
            MapCheckpointRead(
                name=checkpoint["name"],
                latitude=checkpoint["lat"],
                longitude=checkpoint["lon"],
                source="Configured weather-ingestion checkpoint",
            )
            for checkpoint in COASTAL_CHECKPOINTS
            if min_lat <= checkpoint["lat"] <= max_lat
            and min_lon <= checkpoint["lon"] <= max_lon
            and (
                not location_query
                or location_query.casefold() in checkpoint["name"].casefold()
            )
        ]

        return MapLayersRead(
            generated_at=utc_now(),
            reports=reports,
            incidents=incidents,
            predictions=predictions,
            weather_observations=weather_observations,
            alerts=alerts,
            checkpoints=checkpoints,
        )

    async def get_analytics(
        self,
        *,
        user: User,
        min_lat: float,
        max_lat: float,
        min_lon: float,
        max_lon: float,
    ) -> MapAnalyticsRead:
        if user.id is None:
            raise ValueError("Authenticated user ID is unavailable")
        if min_lat >= max_lat or min_lon >= max_lon:
            raise ValueError("Minimum map bounds must be less than maximum bounds")
        if max_lat - min_lat > self.MAX_LATITUDE_SPAN:
            raise ValueError("Map viewport is too large; zoom in to continue")
        if max_lon - min_lon > self.MAX_LONGITUDE_SPAN:
            raise ValueError("Map viewport is too large; zoom in to continue")

        generated_at = ensure_utc(utc_now())
        first_day = generated_at.date() - timedelta(days=6)
        range_start = datetime.combine(first_day, time.min)
        range_end = generated_at.replace(tzinfo=None)
        prediction_range_start = datetime.combine(
            first_day,
            time.min,
            tzinfo=generated_at.tzinfo,
        )
        days = [first_day + timedelta(days=index) for index in range(7)]

        report_conditions: List[Any] = [
            HazardReport.created_at >= range_start,
            HazardReport.created_at <= range_end,
        ]
        if user.role not in self.PRIVILEGED_REPORT_ROLES:
            report_conditions.append(
                or_(
                    HazardReport.status == ReportStatus.VERIFIED,
                    HazardReport.user_id == user.id,
                )
            )

        report_status_statement = select(
            HazardReport.status,
            func.count(HazardReport.id),
        ).where(*report_conditions)
        report_status_statement = self._apply_viewport(
            report_status_statement,
            HazardReport.latitude,
            HazardReport.longitude,
            min_lat,
            max_lat,
            min_lon,
            max_lon,
        ).group_by(HazardReport.status)
        report_status_result = await self.session.execute(report_status_statement)
        report_status_counts = {
            getattr(report_status, "value", report_status): count
            for report_status, count in report_status_result.all()
        }
        total_reports = sum(report_status_counts.values())
        pending_reports = sum(
            report_status_counts.get(report_status.value, 0)
            for report_status in self.PENDING_REPORT_STATUSES
        )

        report_trend_statement = select(
            func.date(HazardReport.created_at),
            HazardReport.hazard_type,
            func.count(HazardReport.id),
        ).where(*report_conditions)
        report_trend_statement = self._apply_viewport(
            report_trend_statement,
            HazardReport.latitude,
            HazardReport.longitude,
            min_lat,
            max_lat,
            min_lon,
            max_lon,
        ).group_by(
            func.date(HazardReport.created_at),
            HazardReport.hazard_type,
        )
        report_trend_result = await self.session.execute(report_trend_statement)

        incident_conditions: List[Any] = [
            HazardEvent.status == "VERIFIED",
            HazardEvent.created_at >= range_start,
            HazardEvent.created_at <= range_end,
        ]
        incident_trend_statement = select(
            func.date(HazardEvent.created_at),
            func.count(HazardEvent.id),
        ).where(*incident_conditions)
        incident_trend_statement = self._apply_viewport(
            incident_trend_statement,
            HazardEvent.latitude,
            HazardEvent.longitude,
            min_lat,
            max_lat,
            min_lon,
            max_lon,
        ).group_by(func.date(HazardEvent.created_at))
        incident_trend_result = await self.session.execute(
            incident_trend_statement
        )
        incident_trend_counts = {
            self._analytics_date(day): count
            for day, count in incident_trend_result.all()
        }
        verified_incidents = sum(incident_trend_counts.values())

        daily_counts = {
            day: {
                "COASTAL_FLOOD": 0,
                "HIGH_WAVE": 0,
                "CYCLONE": 0,
                "COASTAL_EROSION": 0,
                "VERIFIED_INCIDENTS": incident_trend_counts.get(day, 0),
            }
            for day in days
        }
        hazard_counts: Dict[str, int] = {}
        for day_value, hazard_type_value, count in report_trend_result.all():
            day = self._analytics_date(day_value)
            hazard_type = getattr(hazard_type_value, "value", hazard_type_value)
            hazard_type = self._canonical_hazard_type(str(hazard_type))
            hazard_counts[hazard_type] = (
                hazard_counts.get(hazard_type, 0) + count
            )
            if day in daily_counts and hazard_type in {
                "COASTAL_FLOOD",
                "HIGH_WAVE",
                "CYCLONE",
                "COASTAL_EROSION",
            }:
                daily_counts[day][hazard_type] += count

        risk_statement = select(
            PredictionRecord.risk_level,
            func.count(PredictionRecord.id),
        ).where(
            PredictionRecord.timestamp >= prediction_range_start,
            PredictionRecord.timestamp <= generated_at,
        )
        risk_statement = self._apply_viewport(
            risk_statement,
            PredictionRecord.latitude,
            PredictionRecord.longitude,
            min_lat,
            max_lat,
            min_lon,
            max_lon,
        ).group_by(PredictionRecord.risk_level)
        risk_result = await self.session.execute(risk_statement)
        risk_counts = {"low": 0, "medium": 0, "high": 0}
        for risk_level, count in risk_result.all():
            value = getattr(risk_level, "value", risk_level)
            if value == RiskLevel.LOW.value:
                risk_counts["low"] += count
            elif value == RiskLevel.MODERATE.value:
                risk_counts["medium"] += count
            elif value in {RiskLevel.HIGH.value, RiskLevel.EXTREME.value}:
                risk_counts["high"] += count
        risk_total = sum(risk_counts.values())

        alert_statement = (
            select(func.count(Alert.id))
            .join(User, Alert.created_by_user_id == User.id)
            .where(
                Alert.is_active.is_(True),
                or_(Alert.expires_at.is_(None), Alert.expires_at > generated_at),
                User.role.in_(self.ALERT_ISSUER_ROLES),
            )
        )
        alert_statement = self._apply_viewport(
            alert_statement,
            Alert.center_latitude,
            Alert.center_longitude,
            min_lat,
            max_lat,
            min_lon,
            max_lon,
        )
        active_alert_result = await self.session.execute(alert_statement)
        active_alerts = active_alert_result.scalar_one()

        recent_report_statement = select(HazardReport).where(
            *report_conditions
        )
        recent_report_statement = self._apply_viewport(
            recent_report_statement,
            HazardReport.latitude,
            HazardReport.longitude,
            min_lat,
            max_lat,
            min_lon,
            max_lon,
        ).order_by(desc(HazardReport.created_at)).limit(10)
        recent_report_result = await self.session.execute(
            recent_report_statement
        )
        activity: List[MapAnalyticsActivity] = [
            MapAnalyticsActivity(
                id=f"report-{report.id}",
                source_type="report",
                hazard_type=report.hazard_type,
                location_name=report.location_name,
                occurred_at=ensure_utc(report.created_at),
                verification_status=report.status.value,
                severity=report.severity,
            )
            for report in recent_report_result.scalars().all()
        ]

        recent_incident_conditions: List[Any] = [
            HazardEvent.created_at >= range_start,
            HazardEvent.created_at <= range_end,
        ]
        if user.role not in self.EVENT_REVIEW_ROLES:
            recent_incident_conditions.append(HazardEvent.status == "VERIFIED")
        recent_incident_statement = select(HazardEvent).where(
            *recent_incident_conditions
        )
        recent_incident_statement = self._apply_viewport(
            recent_incident_statement,
            HazardEvent.latitude,
            HazardEvent.longitude,
            min_lat,
            max_lat,
            min_lon,
            max_lon,
        ).order_by(desc(HazardEvent.created_at)).limit(10)
        recent_incident_result = await self.session.execute(
            recent_incident_statement
        )
        activity.extend(
            MapAnalyticsActivity(
                id=f"incident-{event.id}",
                source_type="incident",
                hazard_type=event.hazard_type,
                location_name=event.location_name,
                occurred_at=ensure_utc(event.created_at),
                verification_status=event.status,
                severity=event.severity,
            )
            for event in recent_incident_result.scalars().all()
        )
        activity.sort(key=lambda item: item.occurred_at, reverse=True)

        return MapAnalyticsRead(
            generated_at=generated_at,
            range_start=range_start.replace(tzinfo=generated_at.tzinfo),
            range_end=generated_at,
            trends=[
                MapHazardTrendDay(
                    date=day,
                    coastal_flood_reports=daily_counts[day]["COASTAL_FLOOD"],
                    high_wave_reports=daily_counts[day]["HIGH_WAVE"],
                    cyclone_reports=daily_counts[day]["CYCLONE"],
                    coastal_erosion_reports=daily_counts[day]["COASTAL_EROSION"],
                    verified_incidents=daily_counts[day]["VERIFIED_INCIDENTS"],
                )
                for day in days
            ],
            risk_distribution=MapRiskDistribution(
                low=risk_counts["low"],
                medium=risk_counts["medium"],
                high=risk_counts["high"],
                total=risk_total,
            ),
            hazard_distribution=[
                MapHazardDistributionItem(
                    hazard_type=HazardType(hazard_type),
                    count=count,
                )
                for hazard_type, count in sorted(hazard_counts.items())
            ],
            statistics=MapAnalyticsStatistics(
                total_reports=total_reports,
                verified_incidents=verified_incidents,
                pending_reports=pending_reports,
                flagged_reports=None,
                active_alerts=active_alerts,
            ),
            recent_activity=activity[:10],
            flagged_reports_available=False,
        )

    @staticmethod
    def _analytics_date(value: Any) -> date:
        if isinstance(value, datetime):
            return value.date()
        if isinstance(value, date):
            return value
        return date.fromisoformat(str(value))

    @staticmethod
    def _canonical_hazard_type(value: str) -> str:
        if value == "EROSION":
            return HazardType.COASTAL_EROSION.value
        return value
