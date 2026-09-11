import os
import numpy as np
import pandas as pd

def generate_cyclone_dataset(num_samples: int = 2000, seed: int = 42) -> pd.DataFrame:
    """
    Generate realistic cyclone dataset modeling relationships between:
    - central_pressure (hPa)
    - wind_speed (km/h)
    - pressure_drop_per_hour (hPa/h)
    - sea_surface_temp (°C)
    - risk_level: 0 (LOW), 1 (MODERATE), 2 (HIGH), 3 (EXTREME)
    """
    np.random.seed(seed)
    
    central_pressure = np.random.uniform(920.0, 1016.0, num_samples)
    pressure_deficit = np.maximum(0, 1013.25 - central_pressure)
    base_wind = np.sqrt(pressure_deficit) * 11.5
    wind_speed = np.clip(base_wind + np.random.normal(0, 7.0, num_samples), 10.0, 260.0)
    pressure_drop = np.clip(
        (pressure_deficit / 20.0) + np.random.exponential(0.8, num_samples), 
        0.1, 
        8.5
    )
    sea_surface_temp = np.random.uniform(25.0, 32.0, num_samples)
    distance_to_landfall = np.random.uniform(10.0, 600.0, num_samples)
    
    risk_level = []
    for p, w, drop in zip(central_pressure, wind_speed, pressure_drop):
        if w >= 120.0 or p <= 965.0 or (w >= 100.0 and drop > 3.0):
            risk_level.append(3) # EXTREME
        elif w >= 85.0 or p <= 985.0 or (w >= 70.0 and drop > 2.0):
            risk_level.append(2) # HIGH
        elif w >= 55.0 or p <= 1000.0:
            risk_level.append(1) # MODERATE
        else:
            risk_level.append(0) # LOW

    df = pd.DataFrame({
        "central_pressure": np.round(central_pressure, 1),
        "wind_speed": np.round(wind_speed, 1),
        "pressure_drop_per_hour": np.round(pressure_drop, 2),
        "sea_surface_temp": np.round(sea_surface_temp, 1),
        "distance_to_landfall": np.round(distance_to_landfall, 1),
        "risk_level": risk_level
    })
    return df


def generate_flood_dataset(num_samples: int = 2000, seed: int = 42) -> pd.DataFrame:
    """
    Generate realistic coastal inundation dataset modeling:
    - rainfall_24h (mm)
    - tide_level (meters)
    - wave_height (meters)
    - distance_from_coast (km)
    - elevation (meters)
    - risk_level: 0 (LOW), 1 (MODERATE), 2 (HIGH), 3 (EXTREME)
    """
    np.random.seed(seed)
    
    rainfall = np.clip(np.random.exponential(35.0, num_samples), 0.0, 350.0)
    tide_level = np.clip(np.random.normal(2.2, 1.1, num_samples), 0.5, 6.0)
    wave_height = np.clip(np.random.exponential(1.8, num_samples), 0.3, 7.5)
    dist_coast = np.random.uniform(0.1, 15.0, num_samples)
    elevation = np.clip(dist_coast * 1.5 + np.random.normal(2.0, 1.5, num_samples), 0.5, 45.0)
    
    risk_level = []
    for r, t, w, d, el in zip(rainfall, tide_level, wave_height, dist_coast, elevation):
        flood_score = (r / 50.0) * 0.40 + (t / 3.0) * 0.30 + (w / 3.0) * 0.20 - (d / 5.0) * 0.20 - (el / 10.0) * 0.20
        if flood_score >= 1.7 or (r > 150.0 and t > 3.5):
            risk_level.append(3) # EXTREME
        elif flood_score >= 1.1 or (r > 80.0 and t > 2.8):
            risk_level.append(2) # HIGH
        elif flood_score >= 0.6 or r > 40.0:
            risk_level.append(1) # MODERATE
        else:
            risk_level.append(0) # LOW

    df = pd.DataFrame({
        "rainfall_24h": np.round(rainfall, 1),
        "tide_level": np.round(tide_level, 2),
        "wave_height": np.round(wave_height, 2),
        "distance_from_coast": np.round(dist_coast, 2),
        "elevation": np.round(elevation, 1),
        "risk_level": risk_level
    })
    return df


def generate_wave_dataset(num_samples: int = 2000, seed: int = 42) -> pd.DataFrame:
    """
    Generate marine rough sea & wave dataset:
    - wave_height (meters)
    - wave_period (seconds)
    - wind_speed (km/h)
    - swell_height (meters)
    - risk_level: 0 (LOW), 1 (MODERATE), 2 (HIGH), 3 (EXTREME)
    """
    np.random.seed(seed)
    
    wind_speed = np.clip(np.random.exponential(25.0, num_samples), 5.0, 140.0)
    base_height = 0.04 * (wind_speed ** 1.1)
    wave_height = np.clip(base_height + np.random.normal(0, 0.4, num_samples), 0.4, 10.0)
    wave_period = np.clip(np.random.normal(7.5, 2.5, num_samples), 3.0, 18.0)
    swell_height = np.clip(wave_height * 0.65 + np.random.normal(0, 0.3, num_samples), 0.2, 7.0)
    
    risk_level = []
    for h, p, w in zip(wave_height, wave_period, wind_speed):
        energy_index = (h ** 2) * (p / 8.0) + (w / 35.0)
        if energy_index >= 12.0 or h >= 4.5 or w >= 80.0:
            risk_level.append(3) # EXTREME
        elif energy_index >= 7.0 or h >= 3.0 or w >= 55.0:
            risk_level.append(2) # HIGH
        elif energy_index >= 3.5 or h >= 2.0 or w >= 35.0:
            risk_level.append(1) # MODERATE
        else:
            risk_level.append(0) # LOW

    df = pd.DataFrame({
        "wave_height": np.round(wave_height, 2),
        "wave_period": np.round(wave_period, 1),
        "wind_speed": np.round(wind_speed, 1),
        "swell_height": np.round(swell_height, 2),
        "risk_level": risk_level
    })
    return df


def generate_all_datasets(output_dir: str = None):
    if output_dir is None:
        output_dir = os.path.dirname(os.path.abspath(__file__))
    os.makedirs(output_dir, exist_ok=True)
    
    cyclone_df = generate_cyclone_dataset()
    cyclone_path = os.path.join(output_dir, "cyclone_dataset.csv")
    cyclone_df.to_csv(cyclone_path, index=False)
    print(f"Generated {len(cyclone_df)} cyclone samples -> {cyclone_path}")
    
    flood_df = generate_flood_dataset()
    flood_path = os.path.join(output_dir, "flood_dataset.csv")
    flood_df.to_csv(flood_path, index=False)
    print(f"Generated {len(flood_df)} flood samples -> {flood_path}")
    
    wave_df = generate_wave_dataset()
    wave_path = os.path.join(output_dir, "wave_dataset.csv")
    wave_df.to_csv(wave_path, index=False)
    print(f"Generated {len(wave_df)} wave samples -> {wave_path}")

if __name__ == "__main__":
    generate_all_datasets()
