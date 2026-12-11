import os
import joblib
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional
from app.models.role import HazardType, RiskLevel
from app.schemas.prediction import PredictionResult

class CyclonePredictor:
    def __init__(self, model_version: str = "v1.2-ensemble"):
        self.model_name = "GradientBoosting-Cyclone-v1.2"
        self.model_version = model_version
        self.model = None
        self._load_model()

    def _load_model(self):
        # Locate trained joblib model if present
        model_path = os.path.abspath(os.path.join(
            os.path.dirname(__file__), "..", "..", "..", "ml", "models", "cyclone", "cyclone_model.joblib"
        ))
        if os.path.exists(model_path):
            try:
                self.model = joblib.load(model_path)
            except Exception as e:
                print(f"[Warning] Failed to load cyclone model from {model_path}: {e}")
                self.model = None

    def predict(self, features: Dict[str, float]) -> PredictionResult:
        """
        Calculate cyclone probability and severity from meteorological features:
        - wind_speed (km/h)
        - pressure / central_pressure (hPa)
        - pressure_drop_per_hour (hPa/h)
        - sea_surface_temp (°C)
        - distance_to_landfall (km)
        """
        wind_speed = float(features.get("wind_speed", 25.0))
        pressure = float(features.get("pressure", features.get("central_pressure", 1010.0)))
        pressure_drop = float(features.get("pressure_drop_per_hour", 0.5))
        sst = float(features.get("sea_surface_temp", 28.0))
        dist_landfall = float(features.get("distance_to_landfall", 200.0))

        if self.model is not None:
            try:
                input_df = pd.DataFrame([{
                    "central_pressure": pressure,
                    "wind_speed": wind_speed,
                    "pressure_drop_per_hour": pressure_drop,
                    "sea_surface_temp": sst,
                    "distance_to_landfall": dist_landfall
                }])
                pred_class = int(self.model.predict(input_df)[0])
                pred_probs = self.model.predict_proba(input_df)[0]
                
                # Probability of non-low risk (classes 1, 2, 3) or weighted severity
                prob = float(np.sum(pred_probs[1:]) if len(pred_probs) > 1 else pred_probs[0])
                prob = min(0.99, max(0.01, prob))

                risk_map = {
                    0: RiskLevel.LOW,
                    1: RiskLevel.MODERATE,
                    2: RiskLevel.HIGH,
                    3: RiskLevel.EXTREME
                }
                risk_level = risk_map.get(pred_class, RiskLevel.LOW)

                return PredictionResult(
                    hazard_type=HazardType.CYCLONE,
                    probability=round(prob, 2),
                    risk_level=risk_level,
                    model_name=self.model_name + " (Trained ML Pipeline)",
                    model_version=self.model_version,
                    explanation={
                        "wind_speed_kmh": wind_speed,
                        "pressure_hpa": pressure,
                        "pressure_drop_hpa_hr": pressure_drop,
                        "ml_predicted_class": pred_class,
                        "confidence_interval": [round(max(0.0, prob - 0.05), 2), round(min(1.0, prob + 0.05), 2)]
                    }
                )
            except Exception as e:
                print(f"[Warning] ML prediction error, falling back to heuristics: {e}")

        # Physics-based baseline heuristic fallback
        prob = 0.05
        if pressure < 980:
            prob += 0.50
        elif pressure < 1000:
            prob += 0.30
        
        if wind_speed > 80:
            prob += 0.35
        elif wind_speed > 50:
            prob += 0.20

        if pressure_drop > 3.0:
            prob += 0.15

        prob = min(0.98, max(0.02, prob))

        if prob >= 0.75:
            risk_level = RiskLevel.EXTREME
        elif prob >= 0.50:
            risk_level = RiskLevel.HIGH
        elif prob >= 0.30:
            risk_level = RiskLevel.MODERATE
        else:
            risk_level = RiskLevel.LOW

        return PredictionResult(
            hazard_type=HazardType.CYCLONE,
            probability=round(prob, 2),
            risk_level=risk_level,
            model_name=self.model_name + " (Rule-based Heuristic Fallback)",
            model_version=self.model_version,
            explanation={
                "wind_speed_kmh": wind_speed,
                "pressure_hpa": pressure,
                "pressure_drop_hpa_hr": pressure_drop,
                "confidence_interval": [round(max(0.0, prob - 0.05), 2), round(min(1.0, prob + 0.05), 2)]
            }
        )
