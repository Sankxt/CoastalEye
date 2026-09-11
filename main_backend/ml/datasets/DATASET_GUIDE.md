# CoastalEye Disaster Intelligence: Dataset Specification & Engineering Guide

This document specifies the exact dataset schemas, feature definitions, collection procedures, and external meteorological sources needed for training and maintaining the machine learning models in **CoastalEye**.

---

## 1. 🌀 Cyclone Intensity & Risk Prediction Model

### 1.1 Model Objective
To predict the real-time probability of cyclone development/escalation and categorize the risk level (`LOW`, `MODERATE`, `HIGH`, `EXTREME`) using atmospheric state and pressure-wind dynamics.

### 1.2 Feature Dictionary
| Feature Column | Data Type | Physical Unit | Permissible Range | Description |
| :--- | :--- | :--- | :--- | :--- |
| `central_pressure` | `float` | $\text{hPa / mbar}$ | $880.0 - 1025.0$ | Minimum barometric pressure at the storm eye / center |
| `wind_speed` | `float` | $\text{km/h}$ | $0.0 - 320.0$ | 1-minute or 3-minute sustained maximum surface wind speed |
| `pressure_drop_per_hour`| `float` | $\text{hPa/hour}$ | $0.0 - 15.0$ | Rate of pressure change over preceding 3 hours ($\Delta P / \Delta t$) |
| `sea_surface_temp` | `float` | $^\circ\text{C}$ | $20.0 - 35.0$ | Oceanic surface water temperature ($>26.5^\circ\text{C}$ triggers cyclogenesis) |
| `distance_to_landfall`| `float` | $\text{km}$ | $0.0 - 1500.0$ | Geodesic distance from cyclone center coordinates to nearest coastline |
| **`risk_level`** *(Target)*| `int` | Category ($0-3$) | $0, 1, 2, 3$ | `0`: LOW, `1`: MODERATE, `2`: HIGH, `3`: EXTREME |

### 1.3 Target Label Mapping (IMD / Saffir-Simpson)
* **0 - LOW**: Sustained winds $< 55\text{ km/h}$, central pressure $> 1000\text{ hPa}$ (Normal to Depression).
* **1 - MODERATE**: Winds $55 - 84\text{ km/h}$, central pressure $990 - 1000\text{ hPa}$ (Deep Depression / Cyclonic Storm).
* **2 - HIGH**: Winds $85 - 119\text{ km/h}$, central pressure $970 - 989\text{ hPa}$ (Severe / Very Severe Cyclonic Storm).
* **3 - EXTREME**: Winds $\ge 120\text{ km/h}$, central pressure $< 970\text{ hPa}$, rapid drop $\ge 3\text{ hPa/hr}$ (Extremely Severe / Super Cyclone).

### 1.4 Real-World Data Sources
1. **IBTrACS (NOAA)**: [https://www.ncei.noaa.gov/products/international-best-track-archive](https://www.ncei.noaa.gov/products/international-best-track-archive)
2. **IMD Cyclone eAtlas**: Historical tracks for Bay of Bengal and Arabian Sea ([rsmcnewdelhi.imd.gov.in](https://rsmcnewdelhi.imd.gov.in)).
3. **ECMWF ERA5 Reanalysis**: Surface wind velocities (u10, v10) and mean sea level pressure (MSLP).

---

## 2. 🌊 Coastal Inundation & Flood Risk Model

### 2.1 Model Objective
To predict compound coastal flooding driven by simultaneous extreme rainfall, astronomical high tides, wave run-up, and topographic vulnerability.

### 2.2 Feature Dictionary
| Feature Column | Data Type | Physical Unit | Permissible Range | Description |
| :--- | :--- | :--- | :--- | :--- |
| `rainfall_24h` | `float` | $\text{mm}$ | $0.0 - 600.0$ | Cumulative rainfall over the previous 24 hours |
| `tide_level` | `float` | $\text{meters}$ | $-1.0 - 8.0$ | Combined astronomical tide level + meteorological storm surge height |
| `wave_height` | `float` | $\text{meters}$ | $0.0 - 15.0$ | Significant nearshore wave height ($H_s$) |
| `distance_from_coast` | `float` | $\text{km}$ | $0.0 - 50.0$ | Perpendicular distance from active shoreline |
| `elevation` | `float` | $\text{meters}$ | $-5.0 - 200.0$ | Topographical height above mean sea level (MSL) |
| **`risk_level`** *(Target)*| `int` | Category ($0-3$) | $0, 1, 2, 3$ | `0`: LOW, `1`: MODERATE, `2`: HIGH, `3`: EXTREME |

### 2.3 Real-World Data Sources
1. **INCOIS (Indian National Centre for Ocean Information Services)**: Coastal Tidal Gauge telemetry & Storm Surge models.
2. **Open-Meteo Weather API**: Hourly precipitation telemetry (`precipitation_sum` / `rain`).
3. **SRTM / CartoDEM**: High-resolution digital elevation models for coastal topography.

---

## 3. 🌊 Marine High Waves & Rough Sea Predictor

### 3.1 Model Objective
To assess navigation and safety conditions for artisanal fishermen, commercial shipping, and coastal recreation.

### 3.2 Feature Dictionary
| Feature Column | Data Type | Physical Unit | Permissible Range | Description |
| :--- | :--- | :--- | :--- | :--- |
| `wave_height` | `float` | $\text{meters}$ | $0.2 - 14.0$ | Significant wave height ($H_s$) |
| `wave_period` | `float` | $\text{seconds}$ | $2.0 - 25.0$ | Peak wave period ($T_p$) between crests |
| `wind_speed` | `float` | $\text{km/h}$ | $0.0 - 180.0$ | Surface wind velocity driving local sea state |
| `swell_height` | `float` | $\text{meters}$ | $0.0 - 10.0$ | Long-period swell wave component height |
| **`risk_level`** *(Target)*| `int` | Category ($0-3$) | $0, 1, 2, 3$ | `0`: LOW, `1`: MODERATE, `2`: HIGH, `3`: EXTREME |

### 3.3 Real-World Data Sources
1. **INCOIS Ocean State Forecast (OSF)**: Wave height, swell direction, ocean currents.
2. **NOAA Wavewatch III**: Global ocean wave spectral wave energy model outputs.

---

## 4. 📰 Disaster NLP & Social Intelligence Dataset

### 4.1 Feature Structure
* `text`: News headline or crowdsourced citizen alert text.
* `hazard_type`: Label (`cyclone`, `flood`, `high_wave`, `tsunami`, `erosion`, `general_alert`).
* `urgency_score`: Float between $0.0$ (informative) and $1.0$ (immediate life threat/evacuation).
* `location_entities`: List of extracted coastal geographic entities (e.g., `["Puri", "Paradip Port", "Ganjam"]`).

---

## 5. 🔄 Training & Evaluation Workflow

To generate datasets, train all models, and produce `.joblib` model artifacts in `ml/models/`:

```bash
# 1. Generate realistic dataset CSVs
python ml/datasets/generate_datasets.py

# 2. Train all 3 hazard models
python ml/training/train_all.py

# 3. Evaluate models on test sets
python ml/evaluation/evaluate_models.py
```
