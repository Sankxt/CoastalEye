from typing import Optional, List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import select, desc
from app.models.weather import WeatherData
from app.models.ocean import OceanData
from app.utils.geo import haversine_distance_km

class WeatherRepository:
    def __init__(self, session: AsyncSession):
        self.session = session

    async def add_weather_data(self, data: WeatherData) -> WeatherData:
        self.session.add(data)
        await self.session.commit()
        await self.session.refresh(data)
        return data

    async def get_latest_weather_near(self, lat: float, lon: float, radius_km: float = 100.0) -> Optional[WeatherData]:
        statement = select(WeatherData).order_by(desc(WeatherData.timestamp)).limit(50)
        result = await self.session.execute(statement)
        records = result.scalars().all()
        
        closest_record = None
        min_dist = float('inf')
        for rec in records:
            dist = haversine_distance_km(lat, lon, rec.latitude, rec.longitude)
            if dist <= radius_km and dist < min_dist:
                min_dist = dist
                closest_record = rec
        return closest_record

    async def add_ocean_data(self, data: OceanData) -> OceanData:
        self.session.add(data)
        await self.session.commit()
        await self.session.refresh(data)
        return data

    async def get_latest_ocean_near(self, lat: float, lon: float, radius_km: float = 150.0) -> Optional[OceanData]:
        statement = select(OceanData).order_by(desc(OceanData.timestamp)).limit(50)
        result = await self.session.execute(statement)
        records = result.scalars().all()
        
        closest_record = None
        min_dist = float('inf')
        for rec in records:
            dist = haversine_distance_km(lat, lon, rec.latitude, rec.longitude)
            if dist <= radius_km and dist < min_dist:
                min_dist = dist
                closest_record = rec
        return closest_record
