import json
import pytest
from httpx import AsyncClient
from unittest.mock import AsyncMock
from sqlmodel import select

from app.integrations.open_meteo_client import OpenMeteoClient
from app.data_pipeline.weather_ingestion import WeatherIngestionPipeline
from app.models.prediction import PredictionRecord
from app.models.role import HazardType
from app.data_pipeline.weather_ingestion import COASTAL_CHECKPOINTS
from app.utils.geo import haversine_distance_km

@pytest.mark.asyncio
async def test_multi_hazard_predictions_are_saved_with_data_quality(
    client: AsyncClient,
    async_session,
):
    res = await client.get(
        "/api/v1/predictions/multi-hazard?latitude=18.92&longitude=72.83&location_name=Mumbai"
    )
    assert res.status_code == 200
    data = res.json()
    assert "cyclone_prediction" in data
    assert "flood_prediction" in data
    assert "wave_prediction" in data
    assert "composite_risk_score" in data
    assert "overall_risk_level" in data
    assert data["cyclone_prediction"]["probability"] >= 0.0
    assert data["data_quality"]["data_source"] == "FALLBACK_ASSUMPTIONS"
    assert "pressure_drop_per_hour" in data["data_quality"]["used_fallback_inputs"]
    assert "synthetic" in data["data_quality"]["limitations"][0].lower()

    records = (
        await async_session.execute(select(PredictionRecord))
    ).scalars().all()
    assert {record.hazard_type for record in records} == {
        HazardType.CYCLONE,
        HazardType.COASTAL_FLOOD,
        HazardType.HIGH_WAVE,
    }
    for record in records:
        features = json.loads(record.features_json)
        assert features["composite_risk_score"] == data["composite_risk_score"]
        assert features["overall_risk_level"] == data["overall_risk_level"]
        assert features["limitations"]


@pytest.mark.asyncio
async def test_live_refresh_uses_fixed_checkpoint_not_submitted_coordinates(
    client: AsyncClient,
    monkeypatch,
):
    fetch = AsyncMock(return_value={
        "weather_observation_time": "2026-12-11T09:00",
        "marine_observation_time": "2026-12-11T09:00",
        "wind_speed": 36.0,
        "pressure": 1002.0,
        "rainfall": 2.0,
        "rainfall_24h": 8.5,
        "wave_height": 2.4,
        "wave_period": 9.0,
        "swell_wave_height": 1.8,
    })
    monkeypatch.setattr(OpenMeteoClient, "fetch_coastal_weather", fetch)

    res = await client.get(
        "/api/v1/predictions/multi-hazard",
        params={
            "latitude": 18.92,
            "longitude": 72.83,
            "refresh_weather": "true",
        },
    )

    assert res.status_code == 200
    data = res.json()
    closest = min(
        COASTAL_CHECKPOINTS,
        key=lambda point: haversine_distance_km(
            18.92,
            72.83,
            point["lat"],
            point["lon"],
        ),
    )
    fetch.assert_awaited_once_with(closest["lat"], closest["lon"])
    assert data["data_quality"]["data_source"] == "OPEN_METEO_NEAREST_FIXED_CHECKPOINT"
    assert data["data_quality"]["live_refresh_status"] == "UPDATED"
    assert "wind_speed" not in data["data_quality"]["used_fallback_inputs"]
    assert "rainfall_24h" not in data["data_quality"]["used_fallback_inputs"]


@pytest.mark.asyncio
async def test_coastal_checkpoint_ingestion_persists_observations(
    async_session,
    monkeypatch,
):
    pipeline = WeatherIngestionPipeline(async_session)
    fetch = AsyncMock(return_value={
        "temperature": 28.0,
        "pressure": 1005.0,
        "wind_speed": 24.0,
        "rainfall": 0.3,
        "wave_height": 1.7,
        "wave_period": 7.0,
    })
    monkeypatch.setattr(pipeline.client, "fetch_coastal_weather", fetch)

    records = await pipeline.ingest_coastal_telemetry(checkpoints=[{
        "name": "Test Port",
        "lat": 18.9,
        "lon": 72.8,
    }])

    assert len(records) == 1
    assert records[0].location_name == "Test Port"
    assert records[0].wave_height == 1.7
