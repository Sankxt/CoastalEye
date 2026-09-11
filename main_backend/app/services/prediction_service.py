import json
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.prediction_repository import PredictionRepository
from app.repositories.weather_repository import WeatherRepository
from app.models.prediction import PredictionRecord
from app.models.role import HazardType, RiskLevel
from app.schemas.prediction import MultiHazardPredictionResponse
from app.ai.cyclone.predict import CyclonePredictor
from app.ai.flood.predict import CoastalFloodPredictor
from app.ai.high_waves.predict import HighWavePredictor
from app.utils.time import utc_now

class PredictionService:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.pred_repo = PredictionRepository(session)
        self.weather_repo = WeatherRepository(session)
        
        # Load ML model predictors
        self.cyclone_model = CyclonePredictor()
        self.flood_model = CoastalFloodPredictor()
        self.wave_model = HighWavePredictor()

    async def run_multi_hazard_assessment(
        self, 
        latitude: float, 
        longitude: float,
        location_name: Optional[str] = None
    ) -> MultiHazardPredictionResponse:
        # Retrieve latest localized weather data or use coastal defaults
        weather = await self.weather_repo.get_latest_weather_near(latitude, longitude, radius_km=100.0)
        
        wind_speed = weather.wind_speed if weather and weather.wind_speed is not None else 25.0
        pressure = weather.pressure if weather and weather.pressure is not None else 1008.0
        rainfall = weather.rainfall if weather and weather.rainfall is not None else 12.0
        wave_height = weather.wave_height if weather and weather.wave_height is not None else 1.8
        wave_period = weather.wave_period if weather and weather.wave_period is not None else 8.0
        tide_level = weather.tide_level if weather and weather.tide_level is not None else 1.5

        # 1. Run Cyclone Model
        cyclone_pred = self.cyclone_model.predict({
            "wind_speed": wind_speed,
            "pressure": pressure,
            "pressure_drop_per_hour": 1.2
        })

        # 2. Run Flood Model
        flood_pred = self.flood_model.predict({
            "rainfall": rainfall,
            "tide_level": tide_level,
            "wave_height": wave_height,
            "distance_from_coast": 1.5
        })

        # 3. Run Wave Model
        wave_pred = self.wave_model.predict({
            "wave_height": wave_height,
            "wave_period": wave_period,
            "wind_speed": wind_speed
        })

        # 4. Multi-Hazard Composite Risk Calculation (0 - 100)
        # Weighted composite risk formula
        composite_score = round(
            (cyclone_pred.probability * 0.40 + flood_pred.probability * 0.35 + wave_pred.probability * 0.25) * 100.0,
            1
        )

        if composite_score >= 70:
            overall_risk = RiskLevel.EXTREME
        elif composite_score >= 45:
            overall_risk = RiskLevel.HIGH
        elif composite_score >= 25:
            overall_risk = RiskLevel.MODERATE
        else:
            overall_risk = RiskLevel.LOW

        # Persist prediction records asynchronously
        await self.pred_repo.save_prediction(PredictionRecord(
            hazard_type=HazardType.CYCLONE,
            latitude=latitude,
            longitude=longitude,
            location_name=location_name,
            probability=cyclone_pred.probability,
            risk_level=cyclone_pred.risk_level,
            model_name=cyclone_pred.model_name,
            model_version=cyclone_pred.model_version,
            features_json=json.dumps({"wind_speed": wind_speed, "pressure": pressure})
        ))

        return MultiHazardPredictionResponse(
            latitude=latitude,
            longitude=longitude,
            location_name=location_name,
            cyclone_prediction=cyclone_pred,
            flood_prediction=flood_pred,
            wave_prediction=wave_pred,
            composite_risk_score=composite_score,
            overall_risk_level=overall_risk,
            timestamp=utc_now()
        )
