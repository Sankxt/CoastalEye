import os
import joblib
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional
from app.models.role import HazardType, RiskLevel
from app.schemas.prediction import PredictionResult

class HighWavePredictor:
    def __init__(self, model_version: str = "v1.1-et"):
        self.model_name = "ExtraTrees-MarineRoughSea-v1.1"
        self.model_version = model_version
        self.model = None
        self._load_model()

    def _load_model(self):
        model_path = os.path.abspath(os.path.join(
            os.path.dirname(__file__), "..", "..", "..", "ml", "models", "high_waves", "wave_model.joblib"
        ))
        if os.path.exists(model_path):
            try:
                self.model = joblib.load(model_path)
            except Exception as e:
                print(f"[Warning] Failed to load wave model from {model_path}: {e}")
                self.model = None

    def predict(self, features: Dict[str, float]) -> PredictionResult:
        """
        Calculate high wave and rough sea probability from:
        - wave_height (meters)
        - wave_period (seconds)
        - wind_speed (km/h)
        - swell_height (meters)
        """
        wave_height = float(features.get("wave_height", 1.5))
        wave_period = float(features.get("wave_period", 8.0))
        wind_speed = float(features.get("wind_speed", 20.0))
        swell_height = float(features.get("swell_height", wave_height * 0.7))

        if self.model is not None:
            try:
                input_df = pd.DataFrame([{
                    "wave_height": wave_height,
                    "wave_period": wave_period,
                    "wind_speed": wind_speed,
                    "swell_height": swell_height
                }])
                pred_class = int(self.model.predict(input_df)[0])
                pred_probs = self.model.predict_proba(input_df)[0]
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
                    hazard_type=HazardType.HIGH_WAVE,
                    probability=round(prob, 2),
                    risk_level=risk_level,
                    model_name=self.model_name + " (Trained ML Pipeline)",
                    model_version=self.model_version,
                    explanation={
                        "wave_height_m": wave_height,
                        "wave_period_s": wave_period,
                        "wind_speed_kmh": wind_speed,
                        "swell_height_m": swell_height,
                        "ml_predicted_class": pred_class
                    }
                )
            except Exception as e:
                print(f"[Warning] ML prediction error, falling back to heuristics: {e}")

        # Physics-based baseline heuristic fallback
        prob = 0.05
        if wave_height > 4.5:
            prob += 0.65
        elif wave_height > 3.0:
            prob += 0.40
        elif wave_height > 2.0:
            prob += 0.20

        if wave_period > 14.0:
            prob += 0.15
        elif wave_period > 10.0:
            prob += 0.08

        if wind_speed > 60:
            prob += 0.15

        prob = min(0.98, max(0.02, prob))

        if prob >= 0.70:
            risk_level = RiskLevel.EXTREME
        elif prob >= 0.45:
            risk_level = RiskLevel.HIGH
        elif prob >= 0.25:
            risk_level = RiskLevel.MODERATE
        else:
            risk_level = RiskLevel.LOW

        return PredictionResult(
            hazard_type=HazardType.HIGH_WAVE,
            probability=round(prob, 2),
            risk_level=risk_level,
            model_name=self.model_name + " (Rule-based Heuristic Fallback)",
            model_version=self.model_version,
            explanation={
                "wave_height_m": wave_height,
                "wave_period_s": wave_period,
                "wind_speed_kmh": wind_speed
            }
        )
