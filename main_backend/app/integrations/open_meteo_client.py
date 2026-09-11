import httpx
import logging
from typing import Dict, Any, Optional

logger = logging.getLogger(__name__)

class OpenMeteoClient:
    """
    Client for Open-Meteo Weather and Marine APIs.
    Free, open-access, no API keys required.
    """
    WEATHER_URL = "https://api.open-meteo.com/v1/forecast"
    MARINE_URL = "https://marine-api.open-meteo.com/v1/marine"

    async def fetch_coastal_weather(self, latitude: float, longitude: float) -> Dict[str, Any]:
        """Fetch current atmospheric and marine telemetry for coordinates."""
        weather_params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": ["temperature_2m", "relative_humidity_2m", "surface_pressure", "wind_speed_10m", "precipitation"],
            "wind_speed_unit": "kmh"
        }
        marine_params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": ["wave_height", "wave_period", "wave_direction", "swell_wave_height"]
        }

        async with httpx.AsyncClient(timeout=10.0) as client:
            # 1. Fetch atmospheric parameters
            weather_data = {}
            try:
                w_res = await client.get(self.WEATHER_URL, params=weather_params)
                if w_res.status_code == 200:
                    current = w_res.json().get("current", {})
                    weather_data["temperature"] = current.get("temperature_2m")
                    weather_data["humidity"] = current.get("relative_humidity_2m")
                    weather_data["pressure"] = current.get("surface_pressure")
                    weather_data["wind_speed"] = current.get("wind_speed_10m")
                    weather_data["rainfall"] = current.get("precipitation")
            except Exception as e:
                logger.warning(f"Failed to fetch Open-Meteo weather for ({latitude}, {longitude}): {e}")

            # 2. Fetch marine parameters (waves, swells)
            try:
                m_res = await client.get(self.MARINE_URL, params=marine_params)
                if m_res.status_code == 200:
                    current_m = m_res.json().get("current", {})
                    weather_data["wave_height"] = current_m.get("wave_height")
                    weather_data["wave_period"] = current_m.get("wave_period")
                    weather_data["wave_direction"] = current_m.get("wave_direction")
                    weather_data["swell_wave_height"] = current_m.get("swell_wave_height")
            except Exception as e:
                logger.warning(f"Failed to fetch Open-Meteo marine for ({latitude}, {longitude}): {e}")

            return weather_data
