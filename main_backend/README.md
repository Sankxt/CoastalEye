# CoastalEye Backend Architecture (`coastaleye-backend/`)

CoastalEye is an advanced Disaster Decision Support & Real-Time Crowdsourced Hazard Intelligence Backend built with **FastAPI**, **PostgreSQL/PostGIS**, **SQLModel**, and specialized **AI/ML Disaster Predictors**.

---

## 🌊 Core Systems & Modules

1. **Authentication & RBAC**:
   - JWT authentication (access & refresh tokens)
   - Role hierarchy: `SUPER_ADMIN`, `ADMIN`, `MODERATOR`, `AUTHORITY`, `CITIZEN`, `FISHERMAN`, `VOLUNTEER`
   - User reputation and trust scoring

2. **Crowdsourced Hazard Reporting & Verification**:
   - Geotagged hazard submissions (Cyclone, Coastal Flood, High Waves, Storm Surge, Tsunami, Erosion)
   - Media uploads with perceptual image hashing (`dHash`) for duplicate detection
   - Automated AI verification pipeline integrating weather telemetry cross-validation and crowd clustering

3. **Disaster-Specific AI Models & Risk Engine**:
   - **Cyclone Intensity & Risk Predictor** (Pressure drop, wind velocity heuristics)
   - **Coastal Inundation Predictor** (Rainfall, tide level, distance from shoreline)
   - **Marine High Wave & Rough Sea Predictor** (Wave height, period, swell energy)
   - **Composite Multi-Hazard Risk Aggregator** (0–100 scale: Low, Moderate, High, Extreme)

4. **Hazardous News & Social Media NLP Analytics**:
   - Automated extraction of coastal locations, ports, and beaches (Named Entity Recognition)
   - Threat keyword classifier and urgency index scoring
   - Real-time breaking bulletin classification

5. **Geospatial & Real-time Live Map**:
   - GeoJSON FeatureCollection endpoints (`/api/v1/hazards/geojson`)
   - Haversine and spatial radius queries (`/api/v1/hazards/nearby`)
   - Real-time WebSocket event broadcaster (`/ws/hazards`)

6. **Emergency Alerts & Geo-Targeted Notifications**:
   - Administrative and Authority alert issuance
   - Radius-based notification broadcasting to nearby citizens

---

## 🚀 Quickstart & Setup

### 1. Environment Setup
```bash
python -m venv venv
# Windows:
venv\Scripts\activate
# Linux/macOS:
source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

### 2. Seed Database
```bash
python scripts/seed_database.py
```

### 3. Run Development Server
```bash
uvicorn app.main:app --reload --port 8000
```
- Interactive Swagger UI: `http://localhost:8000/docs`
- Redoc API Docs: `http://localhost:8000/redoc`
- System Health: `http://localhost:8000/health`

---

## 🐳 Docker Stack Deployment

To launch the complete stack (FastAPI + PostgreSQL PostGIS + Redis):
```bash
docker-compose up --build
```
