from datetime import datetime, timedelta, timezone

from app.integrations.open_meteo_client import OpenMeteoClient


def test_last_24_hour_rainfall_requires_sufficient_hourly_coverage():
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    timestamps = [
        (now - timedelta(hours=23 - index)).isoformat()
        for index in range(24)
    ]

    total = OpenMeteoClient._rainfall_total_last_24_hours({
        "time": timestamps,
        "precipitation": [1.0] * 24,
    })
    insufficient = OpenMeteoClient._rainfall_total_last_24_hours({
        "time": timestamps[:10],
        "precipitation": [1.0] * 10,
    })

    assert total == 24.0
    assert insufficient is None
