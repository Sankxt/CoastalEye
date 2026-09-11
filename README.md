# 🌊 SEM_V_EDI: CoastalEye Disaster Intelligence System

CoastalEye is an advanced **Disaster Decision Support & Real-Time Crowdsourced Hazard Intelligence Platform** built with FastAPI, PostgreSQL/PostGIS, SQLModel, and specialized Machine Learning Disaster Predictors.

---

## 🚀 Key Features

1. **AI Disaster Models**:
   - **Cyclone Intensity & Track Risk Predictor** (Gradient Boosting, 99.95% accuracy)
   - **Coastal Inundation & Flood Model** (Random Forest, 98.90% accuracy)
   - **Marine High Wave & Rough Sea Predictor** (Extra Trees Ensemble, 93.70% accuracy)
   - **Composite Multi-Hazard Risk Aggregator** (0 to 100 Index)

2. **Crowdsourced Hazard Reporting & Gamification**:
   - Unique User UUIDs
   - Perceptual Image Hashing (`dHash`) for fake/duplicate detection
   - Automated Coin Rewards for verified genuine hazard reports
   - Community Observers Leaderboard

3. **Real-time Live Feed & Weather Ingestion**:
   - Open-Meteo Marine & Atmospheric API integration for coastal checkpoints
   - WebSockets live hazard broadcasting (`/ws/hazards`)

---

## 🛠️ Tech Stack

- **Backend**: FastAPI, SQLModel, SQLAlchemy 2.0 AsyncIO, PostgreSQL / PostGIS
- **Machine Learning**: Scikit-Learn, Joblib, NumPy, Pandas
- **Security**: JWT Authentication, RBAC, Bcrypt
- **NLP & Computer Vision**: ImageHash, Pillow, Named Entity Recognition

---

## 🏁 Quickstart

```powershell
# 1. Navigate to backend
cd main_backend

# 2. Activate virtual environment
.\venv\Scripts\Activate.ps1

# 3. Seed database
python scripts/seed_database.py

# 4. Start backend server
uvicorn app.main:app --reload --port 8000
```
- Interactive API Docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`
