# CoastalEye — Project Audit and Remaining Development Roadmap

**Review date:** 11 December 2026  
**Scope:** Repository-backed status review and forward plan. Phase 5 map analytics
is implemented in the existing map dashboard. Phases 6–10 are planning only;
this task does not implement their features.

## How to read this audit

The repository names Phase 2 in a reporting test, Phase 3 in verification
records, and explicitly documents Phases 4 and 5 in the root README. It does not
contain a complete phase charter for Phases 1–3. For this audit, the first five
phases are mapped to the project’s existing capabilities:

1. Identity, authentication, and role governance.
2. Citizen hazard reporting and evidence uploads.
3. Verification and moderator review.
4. Multi-hazard prediction.
5. Coastal map and analytics.

If a college rubric uses different phase names, update the headings without
changing the implementation findings below. “Implemented” means the
repository has a connected, tested workflow; it does not mean scientifically
validated or production-certified. “Partial” means a useful path exists but a
material capability, integration, or deployment validation is still missing.

## 1. Current architecture

| Area | Verified implementation |
|---|---|
| Frontend | React, TypeScript, Vite, React Router, Leaflet / React-Leaflet. Vitest and Testing Library are used for component tests. No chart package was installed; Phase 5 charts use responsive SVG in the existing map side panel. |
| Backend | FastAPI with async SQLModel / SQLAlchemy services, repositories, Pydantic schemas, JWT authentication, role dependencies, and a hazard WebSocket. See [`main_backend/app/main.py`](./main_backend/app/main.py) and [`main_backend/app/api/router.py`](./main_backend/app/api/router.py). |
| Database | PostgreSQL with PostGIS is supported. Models are initialized with `SQLModel.metadata.create_all`; PostgreSQL-specific additive SQL is run at startup. There is no configured Alembic migration environment, despite Alembic being in the requirements. SQLite is used by the automated backend test fixture. |
| Spatial data | Reports, events, predictions, weather observations, and alerts store latitude/longitude. The map uses bounded viewport queries; there is no authoritative coastal-region polygon dataset or region-management API. |
| ML | Scikit-learn/joblib cyclone, flood, and wave models exist, with checked-in model artifacts and CSVs. The repository’s [`generate_datasets.py`](./main_backend/ml/datasets/generate_datasets.py) and [`train_all.py`](./main_backend/ml/training/train_all.py) generate synthetic data by default. Artifact training provenance is not recorded. |
| External data | Open-Meteo is used for weather/marine refresh at configured fixed checkpoints. Bluesky public-post search has a collector and manual API workflow. No Reddit integration or email provider is configured. |
| Background work | Redis, Celery, and APScheduler dependencies exist, and Redis is in Docker Compose. No durable Celery worker or scheduled ingestion service is wired into the application. Report verification runs synchronously in the request process. |
| Deployment | Docker Compose defines the API, PostgreSQL/PostGIS, and Redis with health checks. The API command uses Uvicorn `--reload`, so this is a development setup, not a production deployment. There is no repository CI workflow. |

### Role architecture

Public registration creates `CITIZEN`; assignment is handled by protected user
management. `UserRoleUpdate` rejects new `FISHERMAN` and `VOLUNTEER` assignments,
but those legacy values remain in the role enum and seed data for compatibility.
The five assignable roles are `SUPER_ADMIN`, `ADMIN`, `MODERATOR`, `AUTHORITY`,
and `CITIZEN`. Trust score and email-verification state are separate user
attributes; an occupation profile is not currently modeled. Email verification
has a stored boolean, but no email-sending or citizen-facing verification flow.

## 2. Phase status summary

| Phase | Current status | Main evidence / remaining limitation |
|---|---|---|
| 1 — Identity and roles | **Implemented, with identity-flow gaps** | Citizen registration, login/refresh, JWT, protected role assignment, and Super Admin controls exist. Email verification is only a flag; legacy roles remain in the enum. |
| 2 — Reporting | **Implemented for the current application workflow** | Citizen report creation, ownership, validation, supported media uploads, report history, duplicate evidence, and report limits exist. Media is stored locally; production object storage and retention controls are not configured. |
| 3 — Verification and review | **Partial** | Evidence runs, heuristic recommendations, retry/history, moderator decisions, and audit history are connected. Verification is synchronous; image classification and authoritative coastal-boundary checks are not configured. |
| 4 — Predictions | **Partial / research prototype** | Cyclone, flood, and high-wave estimators, stored assessments, composite score, and optional Open-Meteo refresh exist. Default training CSVs are generated synthetic samples, some inputs are assumptions, and predictions are not validated forecasts. |
| 5 — Map and analytics | **Implemented for the requested map workflow; deployment validation remains** | Existing Leaflet map, role-aware layers, bounded analytics API, charts, stats, recent activity, and marker-detail/return behavior are integrated. There are no official region boundaries; PostGIS execution has not been tested against a running PostgreSQL instance. |
| 6 — Social intelligence | **Partial existing foundation; roadmap work remains** | Bluesky search/manual ingestion, NLP classification/location extraction, duplicate checks, and candidate event correlation exist. There is no scheduled multi-source collection or retention governance. |
| 7 — Investigation workspace | **Partial existing review workflow** | Moderators can review a report and its evidence. Case grouping, assignments, shared investigation notes, and investigation lifecycle are not modeled. |
| 8 — Alerts and notifications | **Partial** | Alerts can be created and nearby citizens receive in-app notifications. Approval, alert history/update/cancellation, acknowledgements, and email delivery are not complete. |
| 9 — Long-term analytics | **Partial foundation** | Phase 5 provides viewport-scoped seven-day analytics. Historical comparisons, hotspots, prediction-versus-observation evaluation, and impact reporting remain. |
| 10 — Integration and deployment | **Partial development setup** | Docker Compose, health checks, logging setup, and tests exist. Production migrations, workers, CI, monitoring, backup/recovery, and deployment hardening remain. |

## 3. Phase-by-phase plan

### Phase 1 — Identity, authentication, and role governance

**Objective:** Provide secure citizen access and least-privilege operation using
exactly five assignable human roles.

**Features now:** Citizen registration, password login, access/refresh tokens,
profile endpoints, protected role assignment, Super Admin audit/configuration
endpoints, and public-registration role restrictions.

**Backend work:** Preserve `AuthService`, `UserService`, and `require_roles`.
Add a citizen-facing email-verification flow only after an email provider and
token lifecycle are selected. Keep assignment allowlists centralized and deny
legacy role assignment at the API boundary.

**Frontend work:** Keep public registration citizen-only. Add clear
email-verification and account-status UX when the backend workflow exists.
Keep the Super Admin Console separate from operational dashboards.

**Database work:** Keep verification state separate from role and trust. If
legacy role values are eventually removed, first migrate or map existing users
without locking them out. Add verification-token state only with expiry,
single-use, revocation, and audit semantics.

**External integrations:** No email verification provider is configured.
Evaluate a transactional email service before implementation; do not put
provider credentials in source control.

**Testing:** Registration cannot create operational roles; all five supported
roles have route-level permission tests; legacy role assignments fail; role
changes create audit records; expired/reused verification tokens fail.

**Completion criteria / remaining:** Keep the five-role assignment policy
enforced and tested. Implement email verification only if it is in scope.
Separate role, trust, and any future occupation profile in API schemas and UI.

### Phase 2 — Citizen reporting and evidence uploads

**Objective:** Accept attributable citizen reports and preserve submitted
evidence with ownership, validation, and history.

**Features now:** Report create/read/update/cancel, ownership checks, hazard and
coordinate validation, optional timestamps/location names, supported image and
video uploads, duplicate checks, report limits, and report history.

**Backend work:** Continue extending the existing `ReportService` and report
repository instead of creating parallel report APIs. Before production, add
content-signature validation, safe generated storage names, upload scanning,
quotas, retention/deletion policy, and durable storage errors.

**Frontend work:** Keep the citizen report form and report history integrated
with the current dashboard. Make upload progress, retry, and ownership errors
explicit.

**Database work:** Existing report/media tables cover the current flow.
Introduce migrations before future schema changes. Add only fields required
for retention, storage provider/key, and media processing state.

**External integrations:** Media is currently stored under the backend upload
directory. No object-storage provider or malware scanning service is configured.

**Testing:** Validate upload size/type/content, malformed coordinates,
cross-user access, duplicate media, file cleanup on failure, and report
retention behavior.

**Completion criteria / remaining:** Citizen create/list/cancel flows and
ownership tests pass; media can be safely stored and deleted in the deployment
environment; API and UI never report a successful upload when persistence failed.

### Phase 3 — Verification and moderator review

**Objective:** Organize evidence for human decisions without treating model
scores as proof.

**Features now:** Synchronous verification runs are persisted with attempt,
status, version, result, and error fields. Heuristic evidence includes text,
media integrity/duplicate analysis, limited weather plausibility, and
corroboration. New reports remain in human review; moderators can inspect,
retry, and record a final decision.

**Backend work:** Keep recommendations separate from the human decision.
Move expensive processing to a durable worker only after idempotency, retries,
dead-letter handling, and status recovery are implemented. Add metrics for
pipeline latency/failure. Do not claim image classification or geofencing until
real model and authoritative boundary data are configured.

**Frontend work:** Continue using the moderator report-review workflow.
Clearly label heuristic output, unavailable evidence, and final human decision.

**Database work:** `report_verification_runs` and audit history exist. Future
worker jobs need durable task/attempt state and migration-managed indexes.

**External integrations:** Weather data may inform plausibility checks. No
coastal image classifier or authoritative geofence provider/dataset is
configured.

**Testing:** Cover retry bounds, duplicate submission/idempotency, service
failure recovery, human decision permissions, evidence visibility, and
separation between model recommendation and final report status.

**Completion criteria / remaining:** Preserve human review and transparent
evidence results. A production-ready verification phase additionally requires
asynchronous reliability; classifier/boundary claims must remain explicitly
unavailable until separately validated.

### Phase 4 — Multi-hazard prediction

**Objective:** Produce traceable experimental estimates for cyclone,
coastal-flood, and high-wave conditions from recorded observations.

**Features now:** Three scikit-learn predictors, stored `PredictionRecord`s,
composite risk score, data-source/fallback metadata, fixed coastal checkpoints,
and optional Open-Meteo refresh. The three CSV datasets and model artifacts
exist, but the default training workflow generates synthetic samples; artifact
provenance is not captured. Some model inputs (including elevation, distance
from coast/landfall, and pressure change) may be assumptions.

**Backend work:** Preserve the prediction API and stored input provenance.
Version data, code, artifact, and feature schema. Replace assumption-filled
inputs with measured sources only after quality/range checks. Add independent
temporal/geographic holdout evaluation before making operational claims.

**Frontend work:** Present these results as predictions, never as confirmed
incidents or public alerts. Keep observation times, fallback inputs, and a
concise data-quality note visible. The dashboard now avoids a large generic
warning panel while retaining the required model-data disclosure.

**Database work:** Existing prediction records hold risk level and JSON feature
details. Add normalized model/artifact provenance and evaluation-run records
only through migrations and only when a validated data lineage is available.

**External integrations:** Open-Meteo is used at fixed configured checkpoints.
No verified historical coastal flood, storm-surge, elevation, or boundary
dataset is connected.

**Testing:** Test each model with missing/out-of-range inputs, source selection,
stale observations, fixed-checkpoint privacy, persisted provenance, and
prediction-versus-observation evaluation on held-out real data.

**Completion criteria / remaining:** Do not call estimates calibrated or
validated until independent real-world evaluation, model/version provenance,
and drift monitoring are in place. Synthetic CSVs are useful for pipeline
testing, not evidence of forecast skill.

### Phase 5 — Live coastal intelligence map and analytics

**Objective:** Keep the current Leaflet map functional and make its side panel
useful immediately, while keeping reports, verified incidents, and predictions
distinct.

**Features now:** Existing role-aware viewport map layers and filters remain.
The default side panel now renders analytics. Selecting a report, incident, or
prediction replaces analytics with its details; **Back to analytics** clears
the selection. A separate authenticated `GET /api/v1/map/analytics` endpoint
returns database aggregates, and the map refreshes them with viewport changes
and the existing refresh cycle.

**Backend work:** `MapService.get_analytics` applies the map viewport, a
seven-calendar-day UTC range, the same citizen report visibility rules as the
map, and the authorized active-alert issuer policy. PostgreSQL uses the
existing PostGIS viewport helper; aggregate results are not hardcoded.

**Frontend work:** `CoastalMapAnalytics` renders responsive SVG line/donut
charts, statistic cards, and recent activity in the existing side panel. It
has loading, retryable error, and empty-data states. No new chart dependency or
duplicate dashboard was added.

**Database work:** No new tables. Analytics query `hazard_reports`,
`hazard_events`, `predictions`, `alerts`, and `users`.

**Data definitions:** Seven daily buckets are UTC. Four trend lines count
reports by `COASTAL_FLOOD`, `HIGH_WAVE`, `CYCLONE`, and coastal erosion (the
legacy `EROSION` value is normalized to `COASTAL_EROSION`). A separate line
counts only `VERIFIED` `HazardEvent` records. Hazard distribution counts
reports. The risk donut counts stored prediction assessments in the viewport:
`LOW` = low, `MODERATE` = medium, `HIGH` + `EXTREME` = high. It is not a
unique-region estimate. Total/pending reports follow the viewer’s visibility
rules. Verified-incident counts use verified event records. Active alerts are
current at response time. The schema has no separate flagged state, so the UI
reports “Not tracked” rather than returning a fabricated zero.

**Testing:** Focused backend tests cover populated/empty data, date buckets,
role privacy, risk bucketing, alert issuer filtering, and API authentication.
Frontend tests cover default analytics, actual chart values, marker selection,
return-to-analytics, and empty data.

**Completion criteria / remaining:** The requested interaction and analytics
are implemented. Before production acceptance, run the viewport and
expression-index paths against the actual PostgreSQL/PostGIS service and add a
browser-level check. No authoritative coastline/region boundaries are
configured, so “regional” means the visible map bounding box, not a surveyed
coastal region. Seven-day data is only as complete as records actually stored.

### Phase 6 — Social-media intelligence and correlation (in progress)

**Current implementation status:** The first Bluesky-only backend slice is
implemented in the existing collector/service/correlation path. The full phase
is not complete; moderator investigation UI, durable collection state,
observability, and production deployment controls remain future work.

**Objective:** Collect permitted public social signals as attributed,
unverified evidence that can support—but never automatically verify—an
incident.

**Existing foundation:** `/api/v1/social-media/ingest`,
`/api/v1/social-media/posts`, and `/api/v1/social-media/bluesky/search` exist.
The Bluesky collector uses the AT Protocol client; the service normalizes
posts, classifies hazard text, extracts a limited coastal location, estimates
urgency/severity, de-duplicates by platform/post ID, and correlates recent
posts with candidate events. The live Bluesky route has a 48-hour freshness
window. This is not scheduled multi-source collection. The correlation
service explicitly treats confidence as evidence support, not probability.

**Implemented:** New ingestion accepts Bluesky AT Protocol URIs only. The
manual ingest verifies the URI and submitted post text/author against the
provider before storing; unavailable posts return 404. The existing search
remains moderator/admin/super-admin initiated, is limited to 25 results per
request, and surfaces upstream rate-limit responses as HTTP 429 with
`Retry-After` when supplied. Stored-post reads now require the same roles.
Source links and a rule-based hazard relevance score are persisted; the score is
evidence support, not a probability. New candidate events use `DETECTED`;
correlation does not change an existing event's decision status. New event
descriptions/evidence notes do not copy post text. Raw post text and author
handles expire after 30 days; startup and daily cleanup also redact legacy
copies in correlated events. The post identifier and source link remain for
deduplication and attribution.
Reddit and unattended collection are not enabled.

**Remaining backend work:** Add durable collection cursors/run records,
observability, duplicate/repost lineage, and repeatable automated PostgreSQL
integration tests. A disposable PostgreSQL 15 validation has exercised the
current migration and retention path. Do not add Reddit unless official API
access, permitted use, rate limits, privacy, and retention are separately
approved. Do not scrape unsupported platforms.

**Frontend work:** Add attributed signal review inside the future moderator
investigation workspace (Phase 7), not a parallel public “verified events”
feed. Show original source URL/identifier, collection time, extraction
confidence, and unverified status.

**Database work:** Reuse `social_media_posts` and `event_sources`. The current
slice adds source URL, rule-based relevance score, retention expiry, and purge
timestamp through an additive PostgreSQL migration. The existing text and
author fields are nulled at expiry; legacy copies in event descriptions and
source notes are scrubbed while attribution and derived location remain.
Collector-run/cursor state and deduplication lineage are still open work.

**Migration and rollback:** The current startup migration backfills expiry and
valid Bluesky source links without deleting social rows. It is not a versioned
Alembic revision. Keep the added columns on application rollback; do not run a
destructive down migration. Purged text/handles and redacted legacy copies
cannot be reconstructed from the migrated database. A pre-retention app version
may not tolerate nullable post content, so roll forward or restore an approved
backup rather than downgrading after purge. Add versioned Alembic migrations
before production schema evolution.

**External integrations:** Bluesky is the only collector present. Future
providers must use official, permissioned APIs. No Reddit integration currently
exists.

**Scheduled collection architecture:** No scheduled Bluesky collection is
enabled. Docker Compose provides Redis, and Celery is installed, but there is no
Celery app, worker, or beat service; the API currently uses in-process
APScheduler only for daily retention cleanup. Implement collection as a
Celery task triggered by exactly one Celery Beat service, with a Redis lock
(lease/expiry) to prevent duplicate runs across deployments and a PostgreSQL
collection-run record for status, counts, errors, and last success. Configure
the interval, batch limit, and enable flag via environment. Use bounded retries
for transient network failures, honor `Retry-After` on provider limits, and
never retry a rate-limited task immediately. Keep request-triggered search
separate from scheduled collection.

**Testing:** Focused coverage verifies protected stored-post reads, source
validation, malformed/unavailable provider responses, timeouts, rate limits,
duplicate ingestion, and retention cleanup including legacy event copies. The
full backend suite reports **62 passed, 1 skipped, and 41 warnings** (Pydantic
and Starlette deprecations, plus scikit-learn artifact-version mismatches). An
opt-in PostgreSQL integration test passed against a disposable PostgreSQL 15.4
database, validating additive migration/backfill, indexes, constraints,
preserved citizen-report data, and repeatable social-text cleanup in an isolated
schema; the existing development database was not changed. Separate PostgreSQL
checks validated application startup and timezone-aware ingestion. The test
suite exits cleanly after disposing its SQLite engine, and application shutdown
disposes the production engine. An unauthenticated Bluesky public-endpoint
probe returned HTTP 403; authenticated live access was not verified. Add
provider pagination/retry tests when durable collection is implemented.

**Completion criteria:** Approved provider terms and retention policy;
repeatable and observable ingestion; attributable evidence; human review
required; correlation does not automatically verify or issue alerts. The
current Bluesky slice alone does not satisfy all completion criteria.

### Phase 7 — Advanced investigation dashboard (planning only)

**Objective:** Extend the current moderator report-review workflow into a
human-led investigation workspace for related reports, events, and social
evidence.

**Existing foundation:** The moderator can view a report queue, verification
history, evidence, and decision controls. Correlation creates candidate
`HazardEvent`s and `EventSource` links. There is no investigation/case entity,
assignment, investigation note, or investigation lifecycle.

**Backend work:** Add an `InvestigationService` around case creation/grouping,
source linking, assignment, notes, status transitions, and append-only history.
Use existing report/event/source repositories and permission dependencies.
Keep moderator adjudication distinct from authority alert issuance.

**Frontend work:** Extend `ModeratorReportReview` or its existing route into a
case workspace. Include related citizen reports, social evidence, verification
runs, evidence comparison, notes, assignment, and timeline. Avoid creating a
second report-review application.

**Database work:** Likely need investigation/case, case-source association,
assignment, note, and immutable status/audit records. Do not duplicate source
content that is already retained in its canonical table.

**External integrations:** Consume Phase 6’s attributed public-post evidence;
no new provider is required for case management.

**Testing:** Verify moderator-only access, source-link integrity, concurrent
updates, immutable audit history, note visibility, assignment changes, and
that AI evidence cannot change a human decision.

**Completion criteria:** A moderator can follow an incident from candidate
grouping through documented review and decision; every change is attributable;
authorities retain separate official-alert permissions.

### Phase 8 — Authority-controlled alerts and notifications (planning only)

**Objective:** Publish accountable, geographically scoped alerts with lifecycle
management and auditable citizen delivery.

**Existing foundation:** `AlertService` creates an active alert and in-app
notifications for nearby saved citizen locations. `Alert` has a center/radius,
active flag, creator, and optional expiry. Notification list/read APIs exist.
There is no approval workflow, alert edit/cancel endpoint, acknowledgement,
delivery receipt, or email provider. The current create dependency allows
`AUTHORITY`, `ADMIN`, and `SUPER_ADMIN`, which should be reconciled with the
requirement that official public alerts are authority-controlled.

**Backend work:** Define an alert lifecycle (draft, pending approval if needed,
published, updated, cancelled, expired), enforce issuer/approver policy, and
make notifications idempotent. Add an outbox and background delivery worker;
do not let AI publish official alerts.

**Frontend work:** Extend authority alert management for creation, approval,
updates/cancellation, and delivery status. Add citizen alert history,
acknowledgement, and clear official issuer/time/expiry presentation.

**Database work:** Add lifecycle/approval/audit history, delivery attempts and
receipts, acknowledgements, and a durable notification outbox. Store geographic
targets with PostGIS only after authoritative geometry/CRS is defined. Current
circle coverage should remain clearly identified as a radius, not an official
administrative boundary.

**External integrations:** In-app notification exists. Select an email provider
and delivery policy before implementing email; no provider is configured.

**Testing:** Only authorized authority roles can issue official alerts;
approval rules are enforced; expiry/cancellation remove active map visibility;
delivery retries are idempotent; notification privacy and acknowledgements are
user-scoped.

**Completion criteria:** Every published alert has an authorized issuer,
explicit affected area, hazard/severity, start/expiry, audit history, update/
cancellation path, and delivery/acknowledgement state. Models cannot publish.

### Phase 9 — Advanced analytics and impact assessment (planning only)

**Objective:** Produce defensible historical summaries from observed records
and clearly labeled predictions, without inventing regional or vulnerability
data.

**Existing foundation:** Phase 5 provides viewport-scoped seven-day report,
verified-event, stored-prediction, and alert summaries. It is not a long-term
impact-analysis system.

**Backend work:** Extend analytics over versioned time windows, use
PostGIS-backed hotspots only with validated geometries, compare predictions
with later observed incidents, and record the definition/source version for
every metric. Keep observations, reports, verified incidents, predictions,
and impact estimates as separate measures.

**Frontend work:** Add historical filters, region comparisons, severity
distribution, seasonal views, prediction evaluation, and exportable report
views within the existing analytics design. Every chart/export must include
source, time range, aggregation, and missing-data notes.

**Database work:** Start from immutable source timestamps and existing event
records. Add materialized aggregates only after measuring query cost; include
refresh/provenance metadata. Add impact estimates only when a validated source
and method exist. Do not create fabricated historical backfill.

**External integrations:** Authoritative boundary, hazard, and vulnerability
datasets require source licensing, CRS/quality checks, update cadence, and
provenance. No official boundaries or vulnerability data are currently
configured.

**Testing:** Compare aggregate results against hand-calculated fixtures, verify
spatial boundaries and empty periods, test prediction/observation joins and
time leakage, and measure query plans at expected data volume.

**Completion criteria:** Analytics are reproducible and source-attributed;
prediction-versus-observed metrics use independent timestamps; estimated impact
is clearly labeled and withheld when reliable data is absent.

### Phase 10 — Integration, deployment, and operations (planning only)

**Objective:** Make the application safely buildable, migratable, observable,
recoverable, and deployable without secrets in source control.

**Existing foundation:** Docker Compose starts API, PostgreSQL/PostGIS, and
Redis with health checks. `main_backend/app/core/database.py` creates missing
tables and runs raw additive PostgreSQL updates at startup. The API container
uses `--reload`. Redis/Celery dependencies are installed but no worker service
is defined. Tests use SQLite; PostGIS and backup recovery have not been
validated against live services. No CI workflow is present.

**Backend work:** Add Alembic revisions and a migration/rollback policy; wire
durable task processing for verification, social ingestion, and notification
delivery; implement idempotency, structured logs, metrics, tracing, readiness,
and controlled shutdown. Harden upload and authentication controls.

**Frontend work:** Build and test immutable production assets; configure API
origins and error reporting via environment settings; add browser-level
role-based end-to-end tests.

**Database work:** Test forward migration, rollback/restore strategy, PostGIS
extension/index creation, connection pooling, backups, point-in-time recovery,
and retention operations. Avoid destructive resets.

**External integrations:** Keep all tokens, API passwords, database
credentials, and signing keys in secret management. Add monitoring/email
providers only through approved configuration.

**Testing:** CI should run backend/frontend tests, type-check/build, migration
tests on PostgreSQL/PostGIS, role/API integration tests, upload-security
checks, task retry/recovery tests, and restore drills.

**Completion criteria:** Reproducible deployment with pinned/configured
dependencies, migration-managed schema, no development reload server,
least-privilege secrets, tested backups/restores, monitored jobs/API, and
documented incident/recovery procedures.

## 4. Proposed API and service boundaries

| Area | Keep / extend | Add only when the phase is approved |
|---|---|---|
| Reports and review | Existing `/api/v1/reports/*`, `ReportService`, verification runs, and moderator review UI. | Durable verification worker; investigation endpoints in Phase 7. |
| Prediction | Existing `/api/v1/predictions/multi-hazard` and `PredictionService`. | Versioned evaluation/provenance endpoints after real validation data exists. |
| Map and Phase 5 analytics | Existing `/api/v1/map/layers`, new `/api/v1/map/analytics`, and `MapService`. | Extract shared aggregate logic only if Phase 9 needs broader time/region workloads. |
| Social signals | Existing `/api/v1/social-media/*`, `SocialMediaService`, `BlueskyCollector`, and `CorrelationService`. | Provider adapter and scheduled ingestion worker; no unsupported scraping. |
| Alerts | Existing `/api/v1/alerts/*`, `AlertService`, notification service. | Alert lifecycle/approval and notification-outbox APIs in Phase 8. |
| User/roles | Existing auth/user services and role guards. | Verification email flow or policy changes only after role/identity review. |

## 5. Dependencies and implementation order

```text
Phase 1 identity ──> Phase 2 reports ──> Phase 3 verification ──> Phase 7 investigations
         │                   │                    │                       ▲
         │                   └──> Phase 5 map ────┼──> Phase 9 analytics  │
         │                                        │                       │
         └──> Phase 8 authority alerts            └──> Phase 6 social ────┘

Phase 10 migrations, workers, tests, observability, and deployment hardening
is a cross-cutting prerequisite for production use of Phases 6–9.
```

Recommended sequence:

1. Accept Phase 5 after live PostGIS and browser-level checks; keep region
   analytics explicitly viewport-based until authoritative polygons are
   approved.
2. Start Phase 6 with data-use/retention approval and a durable, rate-limited
   Bluesky collector. Treat Reddit as a separate approval, not an assumed
   source.
3. Build Phase 7 around the existing moderator review workflow so every signal
   has an accountable human investigation path.
4. Complete Phase 8’s issuer policy and alert lifecycle before treating map
   alerts as a production public-warning service.
5. Expand Phase 9 only after source definitions and reliable historical data
   are available.
6. Deliver Phase 10 foundations continuously, and require its migration,
   monitoring, backup, security, and recovery criteria before production.

## 6. Cross-cutting security, data-quality, and acceptance requirements

- Preserve the five assignable roles; keep legacy values non-assignable.
  Separate role permissions from trust, email verification, and any future
  occupation profile.
- Enforce authorization in FastAPI endpoints, not only in React navigation.
  Keep report ownership and social-post visibility explicit.
- Social content remains unverified evidence; model scores remain advisory;
  only authorized humans make verification decisions.
- Only the configured authority policy can issue official public alerts. AI
  must never publish an alert.
- Do not collect unsupported social data or retain personal content without
  purpose, terms review, access controls, and an expiry/deletion policy.
- Do not expose secrets in code, logs, analytics, screenshots, or generated
  artifacts. Use environment/secret management and rotate credentials.
- Add migrations before schema evolution. Back up before production changes;
  test recovery instead of relying on a successful backup command.
- Every analytic result identifies its source, geography, timestamp window,
  denominator, and classification rule. Missing measurements produce an
  explicit unavailable state—not a default zero or a fabricated history.
- Do not describe the current model artifacts as validated: repository CSVs
  are generated training samples, artifact provenance is unrecorded, and some
  runtime inputs are assumptions.

## 7. Major risks and mitigations

| Risk | Mitigation |
|---|---|
| Synthetic model training data is mistaken for observed coastal history | Keep the concise disclosure in the UI and attach source/artifact provenance to any future model. Require independent evaluation before operational claims. |
| No authoritative coastal-region boundaries | Use viewport bounding-box language for current analytics. Do not draw, name, or compare official regions until a licensed dataset and CRS are verified. |
| Predictions, social posts, and reports are conflated with confirmed incidents | Keep distinct tables, API fields, chart series, and status wording. Verification remains a human action. |
| Synchronous verification or ingestion blocks API workers | Introduce a durable queue with idempotent jobs, retries, failure visibility, and reconciliation before scaling collection. |
| Social API terms, rate limits, or retained personal data are mishandled | Approve providers first; enforce official API use, rate limits, minimal stored data, and retention/deletion. |
| Alert issuance is broader than authority-only policy | Define issuer/approver roles and test the policy before enabling public alert delivery. |
| Runtime schema changes are difficult to roll back | Establish Alembic revisions and restore testing before adding Phase 6–10 tables. |
| Tests pass on SQLite while PostGIS behavior differs | Add PostgreSQL/PostGIS integration tests for spatial predicates, expression indexes, migrations, and query plans. |
| Model artifact was serialized under a different scikit-learn version | Pin training/runtime versions or retrain; persist artifact provenance and test loading in the deployment image. |

## 8. Recommended next phase

**Complete and validate the Phase 6 slice before starting Phase 7.** The current
implementation keeps Bluesky collection manually initiated and applies the
agreed 30-day text/author retention policy. Verify the migration and cleanup
against PostgreSQL, exercise the authenticated endpoints, and confirm the
moderator workflow can review attributed but unverified evidence. Phase 7
depends on reliable evidence and correlation. Before scheduled or multi-provider
ingestion is enabled, bring forward the Phase 10 migration, worker-reliability,
secret-management, and observability foundations.

## 9. Validation snapshot for this repository change

- Backend: `pytest -q` — **51 passed**. Warnings include existing Pydantic
  configuration deprecations and scikit-learn artifacts serialized under a
  different version than the current test environment. The command remained
  active after printing the passing summary and was stopped after confirming
  the test results.
- Frontend: `npm test -- --maxWorkers=1` — **21 passed**.
- Frontend build: `npm run build` — passed; Vite reports a 549 KB minified JS
  chunk-size warning.
- Frontend lint: `npm run lint` — completed with two existing warnings in
  `AuthContext.tsx` and `CitizenDashboard.tsx`; the new analytics files add no
  lint warnings.
- These tests use SQLite and do not validate live PostgreSQL/PostGIS query
  planning, expression-index creation, or browser-level Leaflet interaction.
