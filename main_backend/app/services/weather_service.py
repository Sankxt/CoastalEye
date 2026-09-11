from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.weather_repository import WeatherRepository
from app.models.weather import WeatherData
from app.models.ocean import OceanData
from app.schemas.weather import WeatherTelemetryIngest

class WeatherService:
    def __init__(self, session: AsyncSession):
        self.weather_repo = WeatherRepository(session)

    async def ingest_weather(self, data_in: WeatherTelemetryIngest) -> WeatherData:
        weather_record = WeatherData(
            latitude=data_in.latitude,
            longitude=data_in.longitude,
            location_name=data_in.location_name,
            temperature=data_in.temperature,
            humidity=data_in.humidity,
            pressure=data_in.pressure,
            wind_speed=data_in.wind_speed,
            wind_direction=data_in.wind_direction,
            rainfall=data_in.rainfall,
            wave_height=data_in.wave_height,
            wave_period=data_in.wave_period,
            tide_level=data_in.tide_level
        )
        return await self.weather_repo.add_weather_data(weather_record)

    async def get_current_weather(self, lat: float, lon: float) -> Optional[WeatherData]:
        return await self.weather_repo.get_latest_weather_near(lat, lon)

    async def get_current_ocean(self, lat: float, lon: float) -> Optional[OceanData]:
        return await self.weather_repo.get_latest_ocean_near(lat, lon)
