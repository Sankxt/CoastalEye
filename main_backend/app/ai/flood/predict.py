import os
import joblib
import pandas as pd
import numpy as np
from typing import Dict, Any, Optional
from app.models.role import HazardType, RiskLevel
from app.schemas.prediction import PredictionResult

class CoastalFloodPredictor:
    def __init__(self, model_version: str = "v1.1-rf"):
        self.model_name = "RandomForest-CoastalInundation-v1.1"
        self.model_version = model_version
        self.model = None
        self._load_model()

    def _load_model(self):
        model_path = os.path.abspath(os.path.join(
            os.path.dirname(__file__), "..", "..", "..", "ml", "models", "flood", "flood_model.joblib"
        ))
        if os.path.exists(model_path):
            try:
                self.model = joblib.load(model_path)
            except Exception as e:
                print(f"[Warning] Failed to load flood model from {model_path}: {e}")
                self.model = None

    def predict(self, features: Dict[str, float]) -> PredictionResult:
        """
        Calculate coastal flood probability based on:
        - rainfall / rainfall_24h (mm)
        - tide_level (meters)
        - wave_height (meters)
        - distance_from_coast (km)
        - elevation (meters)
        """
        rainfall = float(features.get("rainfall", features.get("rainfall_24h", 10.0)))
        tide_level = float(features.get("tide_level", 1.5))
        wave_height = float(features.get("wave_height", 1.2))
        dist_coast = float(features.get("distance_from_coast", 2.0))
        elevation = float(features.get("elevation", max(1.0, dist_coast * 1.5)))

        if self.model is not None:
            try:
                input_df = pd.DataFrame([{
                    "rainfall_24h": rainfall,
                    "tide_level": tide_level,
                    "wave_height": wave_height,
                    "distance_from_coast": dist_coast,
                    "elevation": elevation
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
                    hazard_type=HazardType.COASTAL_FLOOD,
                    probability=round(prob, 2),
                    risk_level=risk_level,
                    model_name=self.model_name + " (Trained ML Pipeline)",
                    model_version=self.model_version,
                    explanation={
                        "rainfall_mm": rainfall,
                        "tide_level_m": tide_level,
                        "wave_height_m": wave_height,
                        "distance_from_coast_km": dist_coast,
                        "elevation_m": elevation,
                        "ml_predicted_class": pred_class
                    }
                )
            except Exception as e:
                print(f"[Warning] ML prediction error, falling back to heuristics: {e}")

        # Baseline heuristic fallback
        prob = 0.05
        if rainfall > 100:
            prob += 0.45
        elif rainfall > 40:
            prob += 0.25

        if tide_level > 4.0:
            prob += 0.30
        elif tide_level > 2.5:
            prob += 0.15

        if wave_height > 3.0:
            prob += 0.15

        # Distance damping
        if dist_coast > 10.0:
            prob *= 0.4
        elif dist_coast > 5.0:
            prob *= 0.7

        prob = min(0.98, max(0.02, prob))

        if prob >= 0.70:
            risk_level = RiskLevel.EXTREME
        elif prob >= 0.50:
            risk_level = RiskLevel.HIGH
        elif prob >= 0.25:
            risk_level = RiskLevel.MODERATE
        else:
            risk_level = RiskLevel.LOW

        return PredictionResult(
            hazard_type=HazardType.COASTAL_FLOOD,
            probability=round(prob, 2),
            risk_level=risk_level,
            model_name=self.model_name + " (Rule-based Heuristic Fallback)",
            model_version=self.model_version,
            explanation={
                "rainfall_mm": rainfall,
                "tide_level_m": tide_level,
                "wave_height_m": wave_height,
                "distance_from_coast_km": dist_coast
            }
        )
