# Crop Health Platform V1.1 — Feasibility Audit

**Audit scope:** Repository inspection only; no application source was modified.

## Executive conclusion

The requested transformation is **workable**, but the repository is not yet a verified live end-to-end product. It has a substantial architecture, separate Farmer App and Official Dashboard directories, FastAPI routes, a canonical PostgreSQL/PostGIS schema, AI/GIS/weather/advisory modules, Docker Compose wiring, and test directories. The main work is integration hardening and evidence-based correction rather than a greenfield rewrite.

The repository must be treated as a **partially integrated demo** until database-backed acceptance tests prove the complete observation lifecycle. Existing documentation describes intended behavior more extensively than the current verification evidence proves.

## Evidence inspected

- `README.md`
- `PROJECT_ANALYSIS.md`
- `docker-compose.yml`
- `.env.example`
- `backend/api/main.py`
- `database/schema/schema.sql`
- `farmer-app/package.json`
- Directory inventories for backend, frontends, database, AI, GIS, weather, surveillance, advisory, communication, expert validation, and tests.

## Current architecture

| Area | Observed state | Assessment |
|---|---|---|
| Farmer UI | Dedicated `farmer-app` React/Vite project with `src`, `public`, state, i18n, and built `dist` directory | Present; preserve as authoritative UI |
| Official UI | Dedicated `official-dashboard` React/Vite project | Present; logically separate already, but endpoint and feature completeness require verification |
| Backend | FastAPI app with routers for auth, observations, fields, weather, expert review, alerts, digital twin, reports, TTS, and media | Broad API surface present |
| Database | PostgreSQL/PostGIS schema with farmer, field, observation, weather, priority event, validation, and notification concepts | Present; canonical schema must be reconciled with ORM/services |
| AI | `ai/image_detection` package and configured model path | Designed and referenced; model availability and real inference remain unverified |
| GIS/surveillance | GIS utilities and a FastAPI lifespan background monitor | Designed and wired at startup; runtime/database behavior unverified |
| External services | Twilio, Google TTS, and weather API configuration points | Configuration-dependent; must not be faked in production |
| Containerization | Compose definitions for PostGIS, backend, both frontends, and Redis | Present; needs a successful clean-environment run |

## Status matrix

Status reflects repository evidence, not claims in the project documentation.

| Feature | UI | API | Backend | Database | External dependency | Status |
|---|---|---|---|---|---|---|
| Registration | Present by design | Auth routes present | Auth service present by structure | Farmer table present | OTP/provider may be needed | **Partially working** |
| Login/Auth | Present by design | Auth router included | Token/session behavior needs runtime proof | Farmer table present | SMS/OTP configuration likely | **Partially working / blocked by config** |
| Field creation | Farmer workflow documented | Fields router included | Service/schema present by structure | Field + PostGIS columns present | Browser GPS optional | **Partially working** |
| Camera | Farmer components documented | Multipart observation endpoint documented | Image handling present by structure | Observation image fields present | Browser permission | **Partially working / blocked by browser permission** |
| Location/GPS | GPS component documented | Location fields in API/schema | Validation needs runtime proof | PostGIS geometry present | Browser permission | **Partially working / blocked by browser permission** |
| Voice | Voice input/TTS components documented | TTS routes included | TTS media service included | Notification-related persistence present | Google credentials / IVR provider | **Blocked by external configuration** |
| Image upload | Flow documented | Observation create route included | Local media service included | Image URL field present | Storage path/permissions | **Partially working** |
| AI diagnosis | Result display documented | Observation route includes result flow | AI package referenced | Diagnosis/confidence fields present | Model file required for real inference | **Blocked by model/config until verified** |
| Observation creation | Form/card flow documented | Route included | Orchestration described | Observation table present | Database required | **Partially working** |
| Weather | Weather views documented | Weather router included | API + fallback described | Weather table present | Weather API optional; fallback local | **Partially working** |
| Surveillance | Dashboard/alerts described | Alerts routes included | Lifespan monitor is wired | Priority event table present | Requires live DB and observations | **Partially working** |
| Hotspots | Map feature described | Alert/digital-twin/report routes present | GIS modules present | Spatial columns/indexes present | PostGIS required | **Partially working / blocked by DB** |
| Expert validation | Dashboard feature described | Expert review router included | Validation modules present | Validation/status schema present | Auth/role enforcement needs proof | **Partially working** |
| Advisory | Farmer/report features described | Reports route included | Advisory modules present | May be derived rather than fully persisted | Knowledge-base completeness | **Partially working** |
| Alerts | Alert screen/dashboard described | Alerts routes included | Dispatch modules present | Notification/priority-event persistence present | Twilio/TTS/push configuration | **Partially working / blocked by config** |
| Dashboard | Separate project exists | Retrieval routes included | Analytics/report services referenced | Depends on real records | Map rendering/browser APIs | **Partially working** |

## Important findings and risks

1. **The intended architecture is feasible.** The repository has the major layers needed for the requested farmer-to-surveillance-to-expert workflow.
2. **Documentation exceeds verification.** `PROJECT_ANALYSIS.md` contains detailed intended flows, but those flows have not been proven against a running PostGIS instance and real API calls in this audit.
3. **Frontend build verification is currently blocked.** `npm run build` failed in both frontends with `vite: Permission denied`, indicating a mounted-filesystem executable-permission problem or broken `node_modules` installation. This is an environment/dependency issue, not proof that the React source is invalid.
4. **Python tests could not run.** `pytest` was unavailable in the active environment. The repository contains test directories, but test pass status is unknown.
5. **Runtime verification was not possible through the attached desktop shell.** The desktop terminal transport failed, and broad recursive scanning over the FUSE-mounted path is restricted. The audit therefore avoids claiming that endpoints or database writes work.
6. **Schema drift is a concrete risk.** The schema uses names such as `image_url`, `diagnosis`, `confidence`, `severity`, and `expert_status`; the existing analysis describes a different richer model using names such as `image_filename`, `ai_diagnosis`, `ai_confidence`, and `ai_severity_score`. ORM and service code must be compared directly to the canonical schema before changes.
7. **Secrets must be rotated.** `.env.example` contains values that look like real Twilio credentials and a weather API key. Even if they are test credentials, they should be considered exposed. Remove secrets from tracked files, revoke/rotate them, and use environment injection.
8. **Demo mode is enabled by default.** `.env.example` sets `DEMO_MODE=true` and a demo SMS number. This is acceptable for local development only and must be explicit in production configuration.
9. **The health endpoint is not sufficient evidence.** It returns subsystem labels such as `operational` without demonstrating database reachability, model availability, or external-provider readiness. It should eventually distinguish liveness from readiness.
10. **Security and role boundaries need verification.** The README describes implicit phone/farmer identity and says JWT/OAuth is not implemented in the core. Official dashboard and expert-validation actions need authenticated, authorized access before live deployment.

## Recommended implementation order

1. Establish a clean reproducible development environment and fix frontend dependency permissions.
2. Start PostGIS and run schema/migrations from a clean volume; verify all ORM models and SQL queries against the canonical schema.
3. Enumerate actual backend routes and frontend API calls; create a contract table for method, path, request shape, response shape, and auth requirements.
4. Prove registration/login and field creation with real database rows.
5. Prove camera upload, GPS capture, observation persistence, and retrieval using a real image.
6. Verify AI model file and inference; if unavailable, expose an explicit unavailable state rather than a fake diagnosis.
7. Verify weather API and local fallback separately.
8. Verify surveillance/hotspot processing with seeded observations and PostGIS queries.
9. Verify expert validation, advisory generation, and notification audit records.
10. Add acceptance tests for the complete chain and make readiness checks truthful.

## Configuration classification

### Must be configured by the operator

- PostgreSQL/PostGIS connection or Docker runtime.
- A real, validated AI model file at the configured model path.
- Production `SECRET_KEY` and secure environment handling.
- Twilio credentials, sender number, and compliance settings if SMS/voice is enabled.
- Google Cloud credentials and IVR/public media URL if TTS/IVR is enabled.
- Weather API key if live weather is required; otherwise use and label the local fallback.
- Public HTTPS URL and CORS allowlist for deployment.
- Browser camera, microphone, and geolocation permissions.

### Can work locally

- FastAPI, React/Vite frontends, local image storage, advisory logic, GIS utilities, PostGIS via Docker, and weather fallback.
- AI inference can work locally if the model and compatible dependencies are installed.
- Redis is present for optional asynchronous processing but is not evidence by itself that queue workers are configured.

## Safe next step

Do not rewrite the UI or claim end-to-end readiness yet. First fix the local install/build environment, remove/rotate exposed-looking credentials, then run a clean database-backed contract and acceptance audit. After that, implement only the specific broken links found by the tests.

## Handoff state

- **Files modified in this audit:** `FEASIBILITY_AUDIT.md` only.
- **Application source modified:** none.
- **Tests performed:** frontend build attempts; both blocked by `vite: Permission denied`. Python test attempt; blocked because `pytest` was unavailable.
- **Known failures:** frontend executable permissions/dependency installation; missing active Python test runner; runtime desktop-shell transport failure.
- **Next coding-agent action:** reproduce the environment cleanly, inspect route/service/model files against `schema.sql`, and execute the first real registration → field → observation database flow.
