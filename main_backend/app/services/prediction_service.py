import json
from datetime import datetime
from typing import Any, Dict, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.cyclone.predict import CyclonePredictor
from app.ai.flood.predict import CoastalFloodPredictor
from app.ai.high_waves.predict import HighWavePredictor
from app.data_pipeline.weather_ingestion import COASTAL_CHECKPOINTS
from app.integrations.open_meteo_client import OpenMeteoClient
from app.models.ocean import OceanData
from app.models.prediction import PredictionRecord
from app.models.role import HazardType, RiskLevel
from app.models.weather import WeatherData
from app.repositories.prediction_repository import PredictionRepository
from app.repositories.weather_repository import WeatherRepository
from app.schemas.prediction import MultiHazardPredictionResponse
from app.utils.geo import haversine_distance_km
from app.utils.time import ensure_utc, utc_now


class PredictionService:
    LIVE_CHECKPOINT_RADIUS_KM = 150.0

    def __init__(self, session: AsyncSession):
        self.session = session
        self.pred_repo = PredictionRepository(session)
        self.weather_repo = WeatherRepository(session)
        self.open_meteo_client = OpenMeteoClient()
        self.cyclone_model = CyclonePredictor()
        self.flood_model = CoastalFloodPredictor()
        self.wave_model = HighWavePredictor()

    @staticmethod
    def _parse_timestamp(value: Any) -> Optional[datetime]:
        if isinstance(value, datetime):
            return value
        if not isinstance(value, str) or not value:
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None

    @staticmethod
    def _nearest_checkpoint(
        latitude: float,
        longitude: float,
    ) -> tuple[Dict[str, Any], float]:
        checkpoint = min(
            COASTAL_CHECKPOINTS,
            key=lambda point: haversine_distance_km(
                latitude,
                longitude,
                point["lat"],
                point["lon"],
            ),
        )
        distance = haversine_distance_km(
            latitude,
            longitude,
            checkpoint["lat"],
            checkpoint["lon"],
        )
        return checkpoint, distance

    async def run_multi_hazard_assessment(
        self,
        latitude: float,
        longitude: float,
        location_name: Optional[str] = None,
        refresh_weather: bool = False,
    ) -> MultiHazardPredictionResponse:
        weather = await self.weather_repo.get_latest_weather_near(
            latitude,
            longitude,
            radius_km=100.0,
        )
        ocean = await self.weather_repo.get_latest_ocean_near(
            latitude,
            longitude,
            radius_km=150.0,
        )

        live_data: Dict[str, Any] = {}
        live_measurement_available = False
        checkpoint_name = None
        checkpoint_distance = None
        live_refresh_status = "NOT_REQUESTED"
        if refresh_weather:
            checkpoint, checkpoint_distance = self._nearest_checkpoint(
                latitude,
                longitude,
            )
            checkpoint_name = checkpoint["name"]
            if checkpoint_distance <= self.LIVE_CHECKPOINT_RADIUS_KM:
                live_data = await self.open_meteo_client.fetch_coastal_weather(
                    checkpoint["lat"],
                    checkpoint["lon"],
                )
                live_data = {
                    key: value
                    for key, value in live_data.items()
                    if value is not None
                }
                live_measurement_available = any(
                    live_data.get(key) is not None
                    for key in (
                        "wind_speed",
                        "pressure",
                        "rainfall_24h",
                        "wave_height",
                        "wave_period",
                        "swell_wave_height",
                    )
                )
                live_refresh_status = (
                    "UPDATED"
                    if live_measurement_available
                    else "UNAVAILABLE"
                )
            else:
                live_refresh_status = "NO_NEARBY_CHECKPOINT"

        used_fallback_inputs: list[str] = []

        def feature(
            name: str,
            *observed_values: Any,
            default: float,
        ) -> float:
            for value in observed_values:
                if value is None:
                    continue
                try:
                    return float(value)
                except (TypeError, ValueError):
                    continue
            used_fallback_inputs.append(name)
            return default

        wind_speed = feature(
            "wind_speed",
            live_data.get("wind_speed"),
            weather.wind_speed if weather else None,
            default=25.0,
        )
        pressure = feature(
            "pressure",
            live_data.get("pressure"),
            weather.pressure if weather else None,
            default=1008.0,
        )
        rainfall = feature(
            "rainfall_24h",
            live_data.get("rainfall_24h"),
            default=12.0,
        )
        wave_height = feature(
            "wave_height",
            live_data.get("wave_height"),
            weather.wave_height if weather else None,
            ocean.wave_height if ocean else None,
            default=1.8,
        )
        wave_period = feature(
            "wave_period",
            live_data.get("wave_period"),
            weather.wave_period if weather else None,
            ocean.wave_period if ocean else None,
            default=8.0,
        )
        tide_level = feature(
            "tide_level",
            weather.tide_level if weather else None,
            default=1.5,
        )
        sea_surface_temp = feature(
            "sea_surface_temp",
            ocean.sea_surface_temp if ocean else None,
            default=28.0,
        )
        swell_height = feature(
            "swell_height",
            live_data.get("swell_wave_height"),
            default=wave_height * 0.7,
        )

        # These fields have no reliable local observation source configured yet.
        pressure_drop = feature(
            "pressure_drop_per_hour",
            default=1.2,
        )
        distance_to_landfall = feature(
            "distance_to_landfall",
            default=200.0,
        )
        distance_from_coast = feature(
            "distance_from_coast",
            default=1.5,
        )
        elevation = feature(
            "elevation",
            default=max(1.0, distance_from_coast * 1.5),
        )

        cyclone_pred = self.cyclone_model.predict({
            "wind_speed": wind_speed,
            "pressure": pressure,
            "pressure_drop_per_hour": pressure_drop,
            "sea_surface_temp": sea_surface_temp,
            "distance_to_landfall": distance_to_landfall,
        })
        flood_pred = self.flood_model.predict({
            "rainfall_24h": rainfall,
            "tide_level": tide_level,
            "wave_height": wave_height,
            "distance_from_coast": distance_from_coast,
            "elevation": elevation,
        })
        wave_pred = self.wave_model.predict({
            "wave_height": wave_height,
            "wave_period": wave_period,
            "wind_speed": wind_speed,
            "swell_height": swell_height,
        })

        composite_score = round(
            (
                cyclone_pred.probability * 0.40
                + flood_pred.probability * 0.35
                + wave_pred.probability * 0.25
            )
            * 100.0,
            1,
        )
        if composite_score >= 70:
            overall_risk = RiskLevel.EXTREME
        elif composite_score >= 45:
            overall_risk = RiskLevel.HIGH
        elif composite_score >= 25:
            overall_risk = RiskLevel.MODERATE
        else:
            overall_risk = RiskLevel.LOW

        if live_measurement_available and (weather or ocean):
            data_source = "OPEN_METEO_AND_STORED_TELEMETRY"
        elif live_measurement_available:
            data_source = "OPEN_METEO_NEAREST_FIXED_CHECKPOINT"
        elif weather or ocean:
            data_source = "STORED_TELEMETRY"
        else:
            data_source = "FALLBACK_ASSUMPTIONS"
        observation_timestamp = (
            self._parse_timestamp(live_data.get("weather_observation_time"))
            or (weather.timestamp if weather else None)
        )
        ocean_timestamp = (
            self._parse_timestamp(live_data.get("marine_observation_time"))
            or (ocean.timestamp if ocean else None)
        )
        assessed_at = utc_now()

        def observation_age_minutes(value: Optional[datetime]) -> Optional[float]:
            if value is None:
                return None
            age = (assessed_at - ensure_utc(value)).total_seconds() / 60.0
            return round(max(0.0, age), 1)

        weather_age_minutes = observation_age_minutes(observation_timestamp)
        ocean_age_minutes = observation_age_minutes(ocean_timestamp)
        limitations = [
            "Training scripts use generated synthetic data unless a labeled CSV is supplied; model artifact provenance is not recorded.",
            "A 24-hour rainfall total is used only when the live hourly series has sufficient coverage; otherwise a demo assumption is used.",
            "Distance from coast, elevation, distance to landfall, and pressure change are demo assumptions, not locally measured inputs.",
            "There is no separate storm-surge model; coastal-flood output uses tide and wave inputs as proxies.",
            "Predictions estimate present conditions and are not official warnings or calibrated probabilities.",
        ]
        if any(
            age is not None and age > 180
            for age in (weather_age_minutes, ocean_age_minutes)
        ):
            limitations.append(
                "At least one stored observation is older than three hours."
            )
        if not live_measurement_available and refresh_weather:
            limitations.append(
                "The live weather refresh was unavailable; stored telemetry or demo assumptions were used."
            )

        prediction_features = {
            "wind_speed": wind_speed,
            "pressure": pressure,
            "pressure_drop_per_hour": pressure_drop,
            "distance_to_landfall": distance_to_landfall,
            "sea_surface_temp": sea_surface_temp,
            "rainfall_24h": rainfall,
            "tide_level": tide_level,
            "wave_height": wave_height,
            "wave_period": wave_period,
            "swell_height": swell_height,
            "distance_from_coast": distance_from_coast,
            "elevation": elevation,
        }
        source_details = {
            "data_source": data_source,
            "used_fallback_inputs": sorted(set(used_fallback_inputs)),
            "model_training_data": "SYNTHETIC_BY_DEFAULT_UNVERIFIED_ARTIFACT",
            "limitations": limitations,
            "composite_risk_score": composite_score,
            "overall_risk_level": overall_risk.value,
            "weather_observation_timestamp": (
                observation_timestamp.isoformat()
                if observation_timestamp
                else None
            ),
            "ocean_observation_timestamp": (
                ocean_timestamp.isoformat()
                if ocean_timestamp
                else None
            ),
            "checkpoint_name": checkpoint_name,
            "checkpoint_distance_km": checkpoint_distance,
        }
        records = []
        for prediction in (cyclone_pred, flood_pred, wave_pred):
            records.append(
                PredictionRecord(
                    hazard_type=prediction.hazard_type,
                    latitude=latitude,
                    longitude=longitude,
                    location_name=location_name,
                    probability=prediction.probability,
                    risk_level=prediction.risk_level,
                    model_name=prediction.model_name,
                    model_version=prediction.model_version,
                    features_json=json.dumps({
                        **prediction_features,
                        **source_details,
                    }),
                    explanation_json=json.dumps(
                        prediction.explanation or {},
                        default=str,
                    ),
                    timestamp=assessed_at,
                )
            )
        await self.pred_repo.save_predictions(records)

        return MultiHazardPredictionResponse(
            latitude=latitude,
            longitude=longitude,
            location_name=location_name,
            cyclone_prediction=cyclone_pred,
            flood_prediction=flood_pred,
            wave_prediction=wave_pred,
            composite_risk_score=composite_score,
            overall_risk_level=overall_risk,
            timestamp=assessed_at,
            data_quality={
                "data_source": data_source,
                "live_refresh_status": live_refresh_status,
                "weather_observation_timestamp": observation_timestamp,
                "ocean_observation_timestamp": ocean_timestamp,
                "weather_observation_age_minutes": weather_age_minutes,
                "ocean_observation_age_minutes": ocean_age_minutes,
                "checkpoint_name": checkpoint_name,
                "checkpoint_distance_km": (
                    round(checkpoint_distance, 1)
                    if checkpoint_distance is not None
                    else None
                ),
                "used_fallback_inputs": sorted(set(used_fallback_inputs)),
                "limitations": limitations,
            },
        )
