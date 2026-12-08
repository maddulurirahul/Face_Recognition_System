# FaceLog AI Final QA and Deployment-Preparation Audit

## Executive decision

**NOT READY FOR DEPLOYMENT.** The local application has passing backend
regression tests, frontend lint/build checks, synthetic browser workflows, and
a clean Python dependency installation. Remaining production blockers are a
live/private Redis service, real deployment domains and CORS verification,
independent consent authorization, a production database/migration/backup
plan, trusted-proxy verification, and production HTTPS/secret management.
No public deployment or real biometric processing was performed or enabled.

## Scope and safeguards

- Used synthetic student/admin fixtures and an isolated QA database for browser
  and concurrency checks. The project database was not read, modified, reset,
  or deleted.
- Face detection was exercised using a generated black 128 x 128 PNG. No real
  photographs or camera capture were used.
- `.env` exists and is excluded by `.gitignore`; its contents were not read.
  The workspace has no `.git` metadata, so tracked-file status could not be
  verified.
- Real biometric enrollment is hard-disabled in code. Synthetic matching
  defaults to disabled and is only intended for isolated test fixtures. No
  public student-matching route was found.
- No production deployment was attempted.

## Final status by milestone

| # | Milestone | Status | Evidence and remaining work |
|---|---|---|---|
| 1 | Project structure and configuration review | PASSED | Reviewed the FastAPI entry point, routers, services, models, database/authentication configuration, frontend pages and package configuration, `.gitignore`, and [DEPLOYMENT.md](./DEPLOYMENT.md). No files were removed. Git tracking and repository history could not be checked because `.git` metadata is absent. |
| 2 | Database handling and integrity review | PARTIALLY VERIFIED | Attendance uniqueness, transaction rollback, and duplicate handling passed unit tests and a two-request concurrency check. SQLite foreign keys are enabled on connections, and an isolated integrity test rejects an orphan attendance row. A configurable `DATABASE_URL` is now supported, but startup still uses `create_all`, no Alembic/migration framework is present, and no backup/restore procedure exists. Existing project data was not read or changed. |
| 3 | Authentication and authorization review | PARTIALLY VERIFIED | Admin login uses password hashing and 30-minute JWTs; protected routers and unauthorized requests were tested, and browser logout cleared the session token and returned to Login. A Redis-backed limit now allows five failures per client IP per 15-minute window, returns 429 when blocked, clears on successful login, and fails closed with 503 if Redis is unavailable. Redis server integration was not run because no Redis service is available here; trusted proxy/client-IP configuration remains a deployment requirement. |
| 4 | Environment variables and secrets review | PARTIALLY VERIFIED | `.env` is ignored, a safe [.env.example](./.env.example) was added, JWT validation remains length-based, and production startup now requires JWT, Redis, database, Fernet, and CORS variables. `.env` contents were not read or printed. Git tracking remains unverified because `.git` metadata is absent. |
| 5 | Backend API testing | PASSED | `python -m unittest discover -s tests -v`: **62 tests passed** in this preparation run, using an in-memory SQLite URL to avoid touching the project database. Coverage includes attendance, duplicates, consent, Redis throttling, CORS, foreign keys, disabled enrollment/matching, unauthorized access, upload validation, and no-face results. |
| 6 | Frontend-browser end-to-end testing | PARTIALLY VERIFIED | Against an isolated API/QA database, browser flows covered login, navigation, student create/search, manual Absent attendance, duplicate feedback, status correction, Dashboard, Reports, Face Recognition, and logout. A generated blank image returned zero faces; the UI kept identity matching unavailable and made no attendance claim. Camera capture, real photos, and a full responsive-device matrix were not tested. Transient aborted fetches appeared during page transitions; tested workflows completed. |
| 7 | Concurrent duplicate-request testing | PASSED | Two simultaneous synthetic requests for the same student/date returned one `created` and one `duplicate`; the isolated database contained exactly one record. Existing tests also verify the database unique constraint. No load testing was performed. |
| 8 | Error handling and logging review | PARTIALLY VERIFIED | Upload reads are capped at 5 MB plus one byte; invalid MIME and oversized inputs are rejected. Synthetic no-face and workflow errors are covered by tests. No real biometric content was used. Logging behavior was not exhaustively instrumented under production-like load. |
| 9 | Deployment configuration and guide | NEEDS FIX | [DEPLOYMENT.md](./DEPLOYMENT.md) now documents Redis, CORS, trusted proxies, migrations, backups, and external variables. Frontend production build passed. Live Redis, HTTPS, production database, reverse proxy, migration execution, and backup restoration remain unverified. |
| 10 | Final security review | NEEDS FIX | No confirmed Critical or High exploitable vulnerability was identified. Consent remains fail-closed, biometric enrollment/matching remains disabled, and dependency audits passed. Live infrastructure and actual deployment domains remain unverified; this is not a penetration test or certification. |

## Security and deployment findings

| # | Severity | File | Lines | Vulnerability | Confidence |
|---|----------|------|-------|---------------|------------|
| 1 | 🟡 MEDIUM | [auth_routes.py](./backend/app/routes/auth_routes.py) | 40-89 | **Mitigated:** login now uses shared Redis counters (5 failures/IP/15 min), returns 429 when blocked, clears after success, and fails closed if Redis is unavailable. Live Redis and trusted-proxy deployment behavior remain unverified. | 9/10 |
| 2 | 🟡 MEDIUM | [people_routes.py](./backend/app/routes/people_routes.py) | 153-159 | **Mitigated fail-closed:** grants now return 503 without an independent authorization verifier; withdrawal stays available. This prevents unverified grants but leaves consent-grant functionality unavailable until a verifier is integrated. | 9/10 |
| 3 | 🟡 MEDIUM | [__init__.py](./backend/app/database/__init__.py) | 17-26 | **Fixed in code:** SQLite foreign-key enforcement is enabled for new connections and an isolated test rejects orphan attendance. Existing project data was not checked; a migration, production database, backup, and restore plan are still needed. | 9/10 |
| 4 | ⚪ LOW | [main.py](./backend/main.py) | 27-36 | CORS is environment-aware: exact restricted origins in production and local origins in development. Production startup rejects missing origins; real deployment origins and live preflight are still unverified. | 10/10 |
| 5 | ⚪ LOW | [requirements.txt](./requirements.txt) | 1-15 | The original `face-recognition/dlib` and `opencv-python` manifest could not build in clean Python 3.13 and conflicted with server packages. It was replaced with pinned DeepFace, RetinaFace, MediaPipe, NumPy, OpenCV, and application packages. A clean Python 3.13 install passed `pip check`, backend imports, and `pip-audit`. MediaPipe and DeepFace declare different OpenCV distribution names, so deployment environments should verify the installed wheel set and avoid unrelated upgrades. | 9/10 |

No Critical or High finding was confirmed. Consent grant is now unavailable
until independent verification is implemented. Real enrollment remains
hard-disabled and synthetic matching remains test-only and off by default.

## Test and verification results

- **Backend:** 62/62 tests passed with BLAS threads constrained and
  `DATABASE_URL=sqlite://` to avoid the project database.
- **API import/OpenAPI:** application import succeeded; `/api/auth/login` and
  `/api/reports/summary` are registered, and no matching endpoint is exposed.
- **Redis live service:** NOT TESTED; no local `redis-server` executable/service
  is available. Mocked Redis tests passed for thresholds, expiry, per-IP scope,
  reset, 429/503 behavior, and timeout configuration.
- **Clean dependency environment:** Python 3.13 installation from revised
  [requirements.txt](./requirements.txt) passed `pip check`, imported `cv2`,
  MediaPipe, DeepFace, RetinaFace, FastAPI, and generated OpenAPI successfully.
- **Python dependency audit:** `pip-audit` was installed only in the isolated
  clean environment and reported `No known vulnerabilities found`.
- **Frontend ESLint:** passed with `NODE_OPTIONS=--max-old-space-size=4096`.
  The first unconstrained invocation exhausted the available Node heap.
- **Frontend production build:** passed; Vite transformed 2,133 modules.
- **Browser/API:** synthetic QA database only; tested workflow outcomes are
  summarized in milestone 6. No camera permission or real image was used.
- **Concurrency:** one synthetic record persisted across two simultaneous
  same-student/same-date requests.
- **Frontend dependency audit:** both production-only and complete `npm audit`
  reports showed zero vulnerabilities.
- **Secret/tracking check:** `.env` is ignored and was not read; Git tracking
  could not be established because the workspace has no `.git` metadata.

## GitHub preparation verification (local only)

- Added the root [README.md](./README.md) with project scope, actual structure,
  setup, tests, safety boundaries, limitations, and future work.
- Expanded [.gitignore](./.gitignore) for environment/secret files,
  environments, generated output, logs, databases/backups, uploads, image and
  biometric data, private certificates/keys, editor files, and OS files.
  Required manifests and model assets remain unignored.
- `.env.example` contains placeholders and loopback/local settings only. Root
  and frontend `.env` files were not read. No secret values were copied into
  documentation.
- A safe source/config scan found no confirmed hardcoded credentials. Matches
  were environment-variable lookups and synthetic/invalid test fixtures; values
  were not emitted.
- Sensitive local paths that must not be uploaded: root `.env`, frontend
  `.env`, `backend/facelog.db`, and `test_images/` (including image/crop files).
  Contents were not inspected. They match ignore rules.
- Git is not initialized in this workspace and the Git executable is
  unavailable. No tracked-file/history check can be performed.
- No Git stage/commit/push, GitHub repository creation, database access, or
  deployment was performed.

## Files changed

### Changes made during this final QA task

- `backend/app/routes/face_routes.py` — bounded upload reads to the configured
  maximum plus one byte before rejecting oversized input.
- `backend/tests/test_face_uploads.py` — added synthetic tests for MIME
  rejection, bounded oversized reads, and empty detection.
- `backend/app/database/__init__.py` — enable SQLite foreign-key enforcement on
  every new connection.
- `backend/app/database/__init__.py` — support explicit `DATABASE_URL`
  configuration while preserving the local SQLite default.
- `backend/app/cors_config.py` — validate development/production CORS origins,
  exact HTTPS production origins, restricted methods/headers, disabled
  credentialed CORS, and required production startup variables.
- `backend/tests/test_cors_config.py` — test allowed/disallowed/missing/malformed
  origins, actual CORS middleware preflight, restricted methods/headers,
  credential behavior, and production startup fail-close behavior.
- `backend/main.py` — apply environment-aware CORS and production startup
  validation.
- `backend/tests/test_database_integrity.py` — verify invalid foreign keys fail
  in an isolated database.
- `backend/app/services/auth_rate_limit.py` — shared Redis login throttling
  service with hashed client-IP keys and fail-closed behavior.
- `backend/app/routes/auth_routes.py` — enforce login throttling and clear
  failures after successful authentication.
- `backend/tests/test_auth_rate_limit.py` — synthetic/mocked coverage for
  threshold, expiry window, per-IP scope, 429/503 responses, and success reset.
- `backend/app/routes/people_routes.py` — deny consent grants until independent
  authorization verification exists while retaining withdrawals.
- `backend/tests/test_consent_routes.py` — verify fail-closed grants and working
  consent withdrawal/template deactivation.
- `requirements.txt` — remove unused `face-recognition/dlib` and unbounded
  OpenCV packages; pin server, Redis, face, and authentication dependencies.
- `.env.example` — provide safe placeholder environment variable names.
- `.gitignore` — exclude sensitive local files, generated data, backups,
  upload/image/biometric folders, keys, and IDE/OS artifacts.
- `README.md` — add the project and local development guide.
- `DEPLOYMENT.md` — document Redis, CORS, trusted proxies, migration planning,
  backup/restore planning, and consent-grant limitation.
- `frontend/src/pages/FaceRecognition.jsx` — made the detection health check
  honor the configured `VITE_API_URL`.
- `QA_AUDIT.md` — recorded this audit and its evidence.

### Earlier implementation changes covered by this audit

These were made in the preceding feature work and were not changed during the
final QA pass:

- `backend/app/services/attendance_service.py`
- `backend/app/routes/attendance_routes.py`
- `backend/app/services/face_matching_workflow.py`
- `backend/app/services/enrollment_service.py`
- `backend/tests/test_attendance_workflow.py`
- `backend/tests/test_face_matching_workflow.py`
- `frontend/src/pages/AttendanceRecords.jsx`
- `frontend/src/pages/AttendanceRecords.css`
- `DEPLOYMENT.md`

## Required actions before deployment

1. Deploy and configure a private authenticated Redis service, verify live
   rate-limits, and configure a trusted proxy to provide actual client IPs.
2. Integrate independently verifiable consent authorization and define consent
   withdrawal, retention, deletion, and audit procedures. Keep real enrollment
   and matching disabled until authorization and reviews are complete.
3. Select a production database, validate referential integrity without
   exposing student data, introduce reviewed migrations, and configure
   encrypted backups plus restore testing.
4. Configure exact production CORS origins, HTTPS, process supervision, secrets
   management/rotation, and database access controls.
5. Perform an OpenCV wheel review in the target deployment OS, because the
   MediaPipe package and DeepFace package declare different distribution names.
   Do not add another unrelated OpenCV distribution or upgrade packages without
   a clean reinstall and `pip check`.
6. Confirm `.env`/secret tracking in the actual Git/CI repository and complete
   browser checks for the target devices and authorized deployment environment.
