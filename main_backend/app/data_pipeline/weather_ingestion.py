import logging
from typing import List, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from app.integrations.open_meteo_client import OpenMeteoClient
from app.repositories.weather_repository import WeatherRepository
from app.models.weather_data import WeatherData

logger = logging.getLogger(__name__)

# Key coastal monitoring checkpoints along Indian shoreline
COASTAL_CHECKPOINTS = [
    {"name": "Mumbai Port", "lat": 18.9438, "lon": 72.8364},
    {"name": "Chennai Marina", "lat": 13.0500, "lon": 80.2824},
    {"name": "Visakhapatnam Port", "lat": 17.6868, "lon": 83.2185},
    {"name": "Kochi Harbor", "lat": 9.9312, "lon": 76.2673},
    {"name": "Puri Coast", "lat": 19.8135, "lon": 85.8312},
    {"name": "Paradip Port", "lat": 20.2644, "lon": 86.6083},
    {"name": "Kolkata / Digha", "lat": 21.6266, "lon": 87.5074},
    {"name": "Kandla Port", "lat": 23.0033, "lon": 70.2198}
]

class WeatherIngestionPipeline:
    def __init__(self, session: AsyncSession):
        self.session = session
        self.client = OpenMeteoClient()
        self.weather_repo = WeatherRepository(session)

    async def ingest_coastal_telemetry(self, checkpoints: List[Dict] = None) -> List[WeatherData]:
        if checkpoints is None:
            checkpoints = COASTAL_CHECKPOINTS

        saved_records = []
        for pt in checkpoints:
            try:
                data = await self.client.fetch_coastal_weather(pt["lat"], pt["lon"])
                if not data:
                    continue

                record = WeatherData(
                    latitude=pt["lat"],
                    longitude=pt["lon"],
                    location_name=pt["name"],
                    temperature=data.get("temperature"),
                    humidity=data.get("humidity"),
                    pressure=data.get("pressure"),
                    wind_speed=data.get("wind_speed"),
                    rainfall=data.get("rainfall"),
                    wave_height=data.get("wave_height"),
                    wave_period=data.get("wave_period"),
                    source="Open-Meteo-Live"
                )
                saved = await self.weather_repo.create(record)
                saved_records.append(saved)
                logger.info(f"Ingested live telemetry for {pt['name']} ({pt['lat']}, {pt['lon']})")
            except Exception as e:
                logger.error(f"Failed to ingest weather for {pt['name']}: {e}")

        return saved_records
