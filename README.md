# FaceLog AI

FaceLog AI is a development-stage, student-focused attendance management
application with administrator access, student records, attendance reporting,
and face **detection** UI/API support.

> **Development status:** Production deployment is not complete. Real student
> biometric enrollment and face matching remain disabled. Automatic face-based
> attendance remains disabled. New consent grants are blocked until an
> independent authorization-verification system exists. Do not use real student
> images or biometric data. Appropriate institutional and student/guardian
> authorization and review are prerequisites before any future biometric use.

## Objectives

- Maintain student-only records and attendance through an administrator UI.
- Provide attendance summaries and reports for recorded student attendance.
- Provide face detection as a separate capability without claiming a student
  identity or automatically marking attendance.
- Keep authentication, consent, encryption, and biometric safeguards enabled.

## Current features

- Administrator login/logout and protected application pages/API routes.
- Dashboard, student registration/search, attendance creation and correction.
- Duplicate attendance prevention and Reports & Analytics.
- Camera-only face detection interface with capture controls where supported by
  the browser. The current backend returns detection results only; it does not
  identify students or record attendance.
- Synthetic-only internal matching workflow is disabled by default; it is not a
  public student-identification API or a production attendance workflow.

## Technology

- Backend: Python, FastAPI, SQLAlchemy, Pydantic, SQLite by default, Redis
  client, JWT authentication, Argon2 password hashing, Fernet encryption.
- Face services: MediaPipe, OpenCV, DeepFace/RetinaFace dependencies.
- Frontend: React, Vite, React Router, Lucide React, ESLint.
- Tests: Python `unittest`; frontend ESLint and Vite production build.

## Project layout

```text
Face_recognition_System/
├── backend/
│   ├── app/
│   │   ├── database/       # SQLAlchemy engine/session
│   │   ├── models/         # Student, attendance, admin, consent, embedding models
│   │   ├── routes/         # Authentication, students, attendance, reports, detection
│   │   └── services/       # Attendance, consent, encryption, detection, matching
│   ├── tests/              # Synthetic/unit tests
│   ├── create_admin.py     # Interactive first-admin setup
│   ├── face_detection_full_range.tflite
│   ├── face_detector.tflite
│   └── main.py             # FastAPI application
├── frontend/
│   ├── src/pages/          # Dashboard, students, attendance, reports, face detection
│   ├── package.json
│   └── package-lock.json
├── requirements.txt
├── .env.example
├── DEPLOYMENT.md
└── QA_AUDIT.md
```

Local-only `test_images/`, environment files, and databases are intentionally
excluded from this tree and must not be uploaded. The repository also contains
some legacy/backup files and a standalone root-level `test_age.py` experiment;
these are not part of the supported student-attendance workflow. Review them
before the first GitHub upload and never run image experiments with real student
photos.

## Prerequisites

- Windows PowerShell.
- Python 3.13 (the pinned dependency set was checked in a clean Python 3.13
  environment).
- Node.js/npm compatible with the Vite version in `frontend/package.json`.
- A private Redis service for successful login; the backend fails closed with
  HTTP 503 when Redis is missing or unavailable.

## Backend setup

From the project root:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\requirements.txt
```

Create a local `.env` from `.env.example` only if one does not already exist:

```powershell
if (-not (Test-Path .\.env)) { Copy-Item .\.env.example .\.env }
```

Edit the local `.env` using a password manager or secure local process. Replace
the placeholders with a strong JWT signing secret and a valid Fernet key; do
not paste secrets into source files, this README, issue trackers, or chat. The
development Redis URL is a loopback example and requires a Redis service on the
same machine.

Create the first administrator interactively (password input is hidden):

```powershell
Set-Location .\backend
..\.venv\Scripts\python.exe .\create_admin.py
```

For an existing database, add another administrator without changing existing
accounts:

```powershell
Set-Location .\backend
..\.venv\Scripts\python.exe .\add_admin.py
```

The script prompts for the username and email and reads the password without
displaying it. It rejects duplicate usernames and emails and stores only an
Argon2 password hash. It does not create, reset, or delete database records
other than the new administrator.

Run the API from the backend directory so the relative local SQLite URL resolves
there:

```powershell
Set-Location .\backend
..\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8001
```

The default development configuration creates missing tables at startup. It is
not a production migration process.

## Frontend setup and local development

In another PowerShell terminal:

```powershell
Set-Location D:\Face_recognition_System\frontend
npm ci
npm run dev -- --host 127.0.0.1
```

The frontend API client defaults to `http://127.0.0.1:8001`. If a different
local API URL is needed, configure `VITE_API_URL` in the frontend environment
(for example `frontend/.env.local`) before starting Vite. Do not put backend
secrets in frontend environment files; `VITE_` variables are exposed to the
browser bundle.

## Tests and checks

Run backend tests from `backend`:

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:OMP_NUM_THREADS = '1'
..\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Run frontend checks from `frontend`:

```powershell
npx eslint .
npm run build
npm audit
```

The latest local QA run reported 62 backend tests passing, frontend ESLint and
build passing, and no known npm or pip-audit vulnerabilities. Re-run checks
after changes; these prior results do not guarantee future results.

## Security and privacy

- Do not upload `.env`, local databases/backups, `test_images/`, face crops,
  uploaded images, biometric embeddings, certificates, or private keys.
- `.gitignore` excludes environment files, local databases, uploads, image/test
  data, biometric artifacts, private-key formats, build output, and local
  development artifacts. Review `git status` before any future upload.
- Never use actual student data in development or tests. Use synthetic fixtures.
- Consent withdrawal disables associated active templates. New consent grants
  fail closed until an independent verifier is integrated.
- JWTs expire after 30 minutes. Login protection uses a shared Redis counter:
  five failed attempts per client IP in a 15-minute window.
- Do not trust arbitrary forwarded-IP headers. Production proxy trust must be
  explicitly limited to known proxy addresses.

## Known limitations

- This is a development-stage project, not production-ready or deployed.
- Real student biometric enrollment, face matching, and face-based attendance
  are disabled. Face detection does not identify a student.
- Consent grants remain unavailable pending independent authorization
  verification.
- Redis, production CORS origins, HTTPS, proxy configuration, and production
  secrets/infrastructure have not been verified against live services.
- SQLite is the local default. There is no reviewed migration framework,
  production database setup, or verified backup/restore procedure.
- Existing project data and the local database were not inspected for this
  preparation task.

## Future development

- Integrate independently verified school and student/guardian authorization
  only after institutional approval, documented consent scope, withdrawal,
  retention/deletion, and audit controls are established.
- Design and test reviewed production database migrations and encrypted
  backup/restore procedures using synthetic data.
- Verify Redis, trusted proxy, production CORS, HTTPS, monitoring, and secret
  rotation in an approved private deployment environment.
- Conduct accessibility, browser/device, security, and privacy reviews before
  considering any production release.

See [DEPLOYMENT.md](./DEPLOYMENT.md) for deployment prerequisites and
[QA_AUDIT.md](./QA_AUDIT.md) for the latest recorded QA evidence and remaining
blockers.
