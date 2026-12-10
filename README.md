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

## Run the frontend with Docker backend

Start the backend, PostgreSQL/PostGIS, and Redis with the Docker Compose steps
below. In a separate PowerShell terminal, start the Vite frontend:

```powershell
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173`. The frontend calls the API at
`http://localhost:8000` by default. To use a different backend host, set
`VITE_API_BASE_URL` in `frontend/.env` to the backend origin (for example,
`http://192.168.1.20:8000`) and restart Vite.

## Authentication

Citizens can register at `POST /api/v1/auth/register` or open `/register` in the
frontend. Public registration always creates a `CITIZEN` account. Login is
available at `/login` and `POST /api/v1/auth/login`.

Provision the first trusted moderator or administrator with the existing
operator-only script. Use a unique password and do not add production secrets
to source control:

```powershell
cd main_backend
python scripts/create_admin.py moderator@example.org "ChangeMe-Strong-123!" "CoastalEye Moderator"
```

The script creates a `SUPER_ADMIN` account; use the existing database/admin
role-management process only for trusted operators. JWT access and refresh
tokens remain bearer credentials; logout clears browser state but a stateless
access token remains technically valid until it expires.

## Citizen proximity alerts

The citizen dashboard uses a private monitoring location and a backend-enforced
radius configured by `COASTAL_ALERT_RADIUS_KM` (default: `25` kilometres).
GPS is requested only when the citizen chooses **Use Current Location**; a
manual latitude/longitude can be saved instead. The monitoring location is
available only to its authenticated owner.

`GET /api/v1/hazard-events/nearby` returns only verified events within the
configured radius of that owner's saved location. The query first applies
indexed latitude/longitude bounds and then checks exact great-circle distance.
If no monitoring location is saved, the result is empty. Emergency alert
notifications are also limited to active citizens within both the alert's
target radius and the configured proximity radius. Moderator event listing
remains available to moderator roles.

The backend currently creates SQLModel tables at startup; this repository does
not contain an Alembic migration environment. The new `monitoring_locations`
table is created by that existing startup initialization and does not alter
existing tables.

## Docker Compose setup

Copy `main_backend/.env.example` to `main_backend/.env`, replace the example
secret and database password, and keep the Docker database URL pointed at the
Compose service named `db`. URL-encode reserved characters in database URL
passwords. Then run:

```powershell
cd main_backend
docker compose up --build
```

Compose waits for PostgreSQL/PostGIS and Redis health checks before starting the
API. The API image installs `greenlet` from `requirements.txt`; container
health is checked through `/health`. The Docker API is available at
`http://localhost:8000` and its OpenAPI documentation at
`http://localhost:8000/docs`.
