# 🌊 SEM_V_EDI: CoastalEye Disaster Intelligence System

CoastalEye is an advanced **Disaster Decision Support & Real-Time Crowdsourced Hazard Intelligence Platform** built with FastAPI, PostgreSQL/PostGIS, SQLModel, and specialized Machine Learning Disaster Predictors.

---

## 🚀 Key Features

1. **Coastal Risk Prediction Prototype**:
   - Cyclone, coastal flood, and high-wave risk estimates
   - Composite multi-hazard score (0 to 100)
   - Optional Open-Meteo refresh through fixed coastal checkpoints
   - Data-source and fallback-input disclosures with each assessment
   - Training scripts use generated synthetic data by default; predictions are
     not scientifically validated or calibrated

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

The application currently stores an `is_email_verified` flag but does not send
verification emails or provide a user-facing verification flow. New citizens
can report without manual approval. Until email verification is implemented,
new citizens are treated as unverified and may create up to three reports per
UTC day. They can still upload evidence; every submitted report goes through the
existing AI verification pipeline. The daily limit is enforced by the backend.

The supported operational roles are `SUPER_ADMIN`, `ADMIN`, `MODERATOR`,
`AUTHORITY`, and `CITIZEN`. Only a super administrator can assign administrator
roles. Existing `FISHERMAN` and `VOLUNTEER` records remain compatible, but these
legacy roles cannot be newly assigned.

After signing in, `SUPER_ADMIN` accounts open the separate `/admin` console.
It supports account role and activation management, audit-history review, safe
operational configuration, and system health. The same account can open the
existing moderator workspace from the console. Audit and account-management
endpoints enforce Super Admin access on the backend; system configuration does
not expose credentials or secret values.

`ADMIN` accounts open a separate `/administrator` operations dashboard. It
supports account lookup and assignment of `CITIZEN`, `MODERATOR`, or
`AUTHORITY` roles, plus a global view of active emergency alerts and a link to
the hazard-review workspace. ADMIN accounts cannot assign or manage ADMIN and
SUPER_ADMIN accounts, deactivate accounts, view audit history, or change
system configuration; those controls remain exclusive to SUPER_ADMIN.

Provision the first trusted moderator or administrator with the existing
operator-only script. Use a unique password and do not add production secrets
to source control:

```powershell
cd main_backend
python scripts/create_admin.py moderator@example.org "ChangeMe-Strong-123!" "CoastalEye Moderator"
```

To provision or reset a dedicated `MODERATOR` account:

```powershell
cd main_backend
python scripts/create_moderator.py moderator@example.org "ChangeMe-Strong-123!" "CoastalEye Moderator"
```

The script creates a `SUPER_ADMIN` account; use the existing database/admin
role-management process only for trusted operators. JWT access and refresh
tokens remain bearer credentials; logout clears browser state but a stateless
access token remains technically valid until it expires.

## Citizen hazard reporting

Citizens submit reports from `/citizen/reports/new` or the dashboard reporting
dialog. Reports require a title, description, hazard category, and valid
latitude/longitude. Incident date/time, location name, GPS accuracy, and
supported image/video evidence can also be supplied.

Citizen report endpoints use JWT authentication and ownership checks:

- `POST /api/v1/reports/`
- `GET /api/v1/reports/my`
- `GET /api/v1/reports/{report_id}`
- `PATCH /api/v1/reports/{report_id}`
- `POST /api/v1/reports/{report_id}/media`
- `DELETE /api/v1/reports/{report_id}/media/{media_id}`
- `POST /api/v1/reports/{report_id}/cancel`
- `GET /api/v1/reports/nearby`

Supported media are JPEG, PNG, WebP, MP4, and WebM, with a 10 MB per-file
limit. Reports are correlated with nearby events and evaluated through the
evidence and human-review flow below.

### Multi-stage verification and human review

Report creation and each successful media upload run the evidence pipeline
synchronously. Each run is persisted with its status, attempt number, model/rule
version, structured evidence, and any processing error. New reports remain in
`NEEDS_HUMAN_REVIEW`; heuristic scores and possible duplicates are advisory and
do not automatically approve or reject a citizen report. Coin rewards are
issued only after an authorized moderator verifies a report.

The pipeline records image integrity/metadata, rule-based hazard text analysis,
possible duplicate matches, and geographic and temporal checks. The score is a
heuristic evidence assessment, not a calibrated probability. No coastal image
classifier, authoritative coastal-boundary dataset, or labeled image dataset
is currently configured: image analysis reports `MODEL_NOT_CONFIGURED`, and
coastal geofence checks are marked `NOT_CONFIGURED`. Missing evidence is
reported as unavailable rather than treated as evidence against a report.

Moderators, administrators, and super administrators can open
`/moderator/reports` to inspect evidence and verification history, retry a
failed run, and record a final decision. The corresponding protected endpoints
are:

- `GET /api/v1/reports/review-queue`
- `GET /api/v1/reports/{report_id}/verification`
- `POST /api/v1/reports/{report_id}/verification/retry`
- `PUT /api/v1/reports/{report_id}/verify`

Retries are limited by `REPORT_VERIFICATION_MAX_RETRIES` (default `3`).
Duplicate matching uses `REPORT_DUPLICATE_RADIUS_KM` (default `15`),
`REPORT_DUPLICATE_WINDOW_HOURS` (default `24`),
`REPORT_DUPLICATE_IMAGE_HASH_DISTANCE` (default `6`), and
`REPORT_DUPLICATE_TEXT_THRESHOLD` (default `0.82`). The incident age window is
configured by `REPORT_TEMPORAL_MAX_AGE_DAYS` (default `30`). The pipeline runs
in the API request process; Redis/Celery is not yet wired for durable background
execution.

### Preparing an image dataset

Arrange labeled images in class folders, for example
`dataset/flood/` and `dataset/wave/`, then generate a reproducible manifest:

```powershell
cd main_backend
python scripts/prepare_image_dataset.py ..\path\to\dataset ..\path\to\image-manifest.csv --seed 42
```

The manifest contains relative paths, labels, SHA-256 hashes, and deterministic
train/validation/test assignments (70/15/15 by default). Exact duplicate image
files are kept in the same split to prevent train/test leakage; identical image
content with conflicting folder labels is rejected. This prepares data only;
it does not train a classifier or provide model metrics.

## Phase 4: coastal hazard predictions

The multi-hazard endpoint returns cyclone, coastal-flood, and high-wave
estimates plus a weighted composite score:

```text
GET /api/v1/predictions/multi-hazard?latitude=18.92&longitude=72.83
```

Citizens can view these estimates in the dashboard after saving a monitoring
location, then select **Refresh and assess** to request a current reading.

By default, the service uses the nearest stored weather/marine telemetry. To
request a current Open-Meteo reading, add `&refresh_weather=true`. The backend
selects the nearest configured coastal checkpoint within 150 km and sends that
fixed checkpoint coordinate to Open-Meteo—not the supplied citizen coordinates.
The response states the source, observation time, unavailable inputs filled by
demo assumptions, and known limitations. Each individual hazard result and its
input features are saved to the predictions table; the composite score is
calculated for the response.

The training scripts in `main_backend/ml/training/` generate synthetic data
when no labeled CSV is supplied. Therefore, the current model outputs are
prototype estimates—not validated forecasts or calibrated probabilities.
Coastal-flood estimates use tide and wave inputs as proxies; a separate
storm-surge model and verified historical training dataset are not configured.
Rainfall 24-hour totals are used only when the live hourly series has adequate
coverage; otherwise the response identifies the demo assumption. Elevation and
distance from coast are not sourced from authoritative local datasets. Do not
use these estimates for emergency decisions.

To regenerate the demo datasets and model artifacts, run from `main_backend`:

```powershell
python ml/training/train_all.py
```

This overwrites the demo datasets/models. Supply labeled CSVs directly to the
individual training functions when working with real historical observations;
the prediction response currently marks model-artifact provenance as
unverified.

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
not contain an Alembic migration environment. New
`monitoring_locations` and `report_verification_runs` tables are created by that
existing startup initialization and do not alter existing tables.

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
