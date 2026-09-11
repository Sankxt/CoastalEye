import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_multi_hazard_predictions(client: AsyncClient):
    res = await client.get("/api/v1/predictions/multi-hazard?latitude=18.92&longitude=72.83&location_name=Mumbai")
    assert res.status_code == 200
    data = res.json()
    assert "cyclone_prediction" in data
    assert "flood_prediction" in data
    assert "wave_prediction" in data
    assert "composite_risk_score" in data
    assert "overall_risk_level" in data
    assert data["cyclone_prediction"]["probability"] >= 0.0
