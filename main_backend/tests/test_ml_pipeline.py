import pytest
from ml.training.train_cyclone import train_cyclone_model
from app.ai.cyclone.predict import CyclonePredictor
from app.ai.flood.predict import CoastalFloodPredictor
from app.ai.high_waves.predict import HighWavePredictor
from app.models.role import HazardType, RiskLevel

def test_cyclone_predictor_ml():
    predictor = CyclonePredictor()
    # Test severe cyclone inputs
    result = predictor.predict({
        "central_pressure": 945.0,
        "wind_speed": 130.0,
        "pressure_drop_per_hour": 4.5,
        "sea_surface_temp": 30.5,
        "distance_to_landfall": 60.0
    })
    assert result.hazard_type == HazardType.CYCLONE
    assert result.probability >= 0.70
    assert result.risk_level in [RiskLevel.HIGH, RiskLevel.EXTREME]

def test_flood_predictor_ml():
    predictor = CoastalFloodPredictor()
    # Test severe inundation inputs
    result = predictor.predict({
        "rainfall_24h": 140.0,
        "tide_level": 4.2,
        "wave_height": 3.5,
        "distance_from_coast": 0.8,
        "elevation": 2.0
    })
    assert result.hazard_type == HazardType.COASTAL_FLOOD
    assert result.probability >= 0.50

def test_wave_predictor_ml():
    predictor = HighWavePredictor()
    # Test calm vs rough sea
    result_calm = predictor.predict({
        "wave_height": 0.8,
        "wave_period": 5.0,
        "wind_speed": 12.0,
        "swell_height": 0.5
    })
    assert result_calm.risk_level == RiskLevel.LOW

    result_rough = predictor.predict({
        "wave_height": 5.2,
        "wave_period": 14.0,
        "wind_speed": 85.0,
        "swell_height": 4.0
    })
    assert result_rough.risk_level in [RiskLevel.HIGH, RiskLevel.EXTREME]


def test_training_rejects_a_missing_explicit_dataset(tmp_path):
    with pytest.raises(FileNotFoundError, match="training dataset not found"):
        train_cyclone_model(
            data_path=str(tmp_path / "missing.csv"),
            save_dir=str(tmp_path / "models"),
        )
