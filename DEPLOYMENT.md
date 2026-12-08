# FaceLog AI Deployment Preparation

## Current release boundary

This project is not configured for public production deployment. It uses a local
SQLite database, development CORS origins, and has no deployment manifest or
database migration system. Review and configure those items before exposing the
application outside a trusted development network.

Real student biometric enrollment is blocked in code. The legacy
`BIOMETRIC_ENROLLMENT_ENABLED` environment variable does not enable it.
`BIOMETRIC_SYNTHETIC_MATCHING_TEST_ENABLED` is only for isolated synthetic
workflow tests; it does not authorize real-student matching. There is no public
matching or attendance-from-face endpoint.

## Required configuration names

Provide secrets through a deployment secret manager or protected environment
configuration. Never commit or log their values.

- `JWT_SECRET_KEY` — required signing secret; the application rejects values
  shorter than 32 characters.
- `ENVIRONMENT` — set to `production` outside local development.
- `CORS_ALLOWED_ORIGINS` — required in production; comma-separated exact HTTPS
  frontend origins. Wildcards and placeholder domains are not accepted.
- `DATABASE_URL` — required in production. Never use a public or project-root
  SQLite path for a shared production deployment.
- `REDIS_URL` — required shared Redis connection URL for administrator login
  rate limiting. Login fails closed with HTTP 503 if Redis is missing or
  unavailable. Keep Redis on a private network and use authenticated TLS
  connections in production.
- `BIOMETRIC_ENCRYPTION_KEY` — Fernet key required by embedding encryption.
- `VITE_API_URL` — frontend build-time API base URL.
- `BIOMETRIC_ENROLLMENT_ENABLED` — retained only for compatibility; it cannot
  enable enrollment.
- `BIOMETRIC_SYNTHETIC_MATCHING_TEST_ENABLED` — keep unset or `false` in normal
  deployment. Tests may enable it only for isolated synthetic fixtures.

New biometric consent grants are disabled until an independent authorization
verifier is integrated. Consent withdrawal remains available.

The project-root `.env` is ignored by `.gitignore`. Confirm repository tracking
and deployment secret handling in the actual Git/CI environment before release.

## Local development

From the project root, install backend requirements into the existing virtual
environment and start a private Redis service, then run:

```powershell
.\venv\Scripts\python.exe -m pip install -r .\requirements.txt
$env:REDIS_URL = "redis://localhost:6379/0"
Set-Location .\backend
..\venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8001
```

In another terminal:

```powershell
Set-Location .\frontend
npm install
npm run dev -- --host 127.0.0.1
```

For a frontend production build:

```powershell
Set-Location .\frontend
npm run build
```

Set `VITE_API_URL` before building when the API is not at the frontend's
development default. The project currently has no production reverse-proxy,
TLS, process-manager, or deployment configuration.

## Production requirements before release

- Terminate HTTPS at a maintained reverse proxy or hosting platform; do not
  transmit administrator credentials or bearer tokens over plain HTTP.
- Replace development CORS origins with the exact deployed frontend origins.
  Set `ENVIRONMENT=production` and `CORS_ALLOWED_ORIGINS` to comma-separated
  exact HTTPS origins. The backend rejects missing, wildcard, or malformed
  production origins at startup.
- Use a supported, backed-up database and a reviewed migration process before
  moving away from SQLite. Set `DATABASE_URL` explicitly in production. Keep
  database and backup files outside public web roots and restrict filesystem
  access.
- Back up the database on a documented schedule. Encrypt backups, restrict
  access, periodically test restoration, and define recovery objectives.
- Define retention, access, deletion, breach-response, and backup-expiration
  policies for biometric consent records and encrypted embeddings before any
  authorized biometric deployment. Consent withdrawal must disable templates;
  deletion and backup expiry need a separately reviewed operational process.
- Obtain and document school and student/guardian authorization, complete a
  privacy/security review, and perform a separately approved implementation
  review before considering real biometric enrollment or identification.
- Keep authentication enabled for all management, attendance, reporting, and
  face-detection API routes. Protect JWT and Fernet secrets and rotate them
  under a documented incident procedure.
- Keep Redis private, authenticated, and available to every application
  worker. Configure the trusted proxy/ASGI deployment to provide the actual
  client IP; do not trust arbitrary forwarded-IP headers. Login requests fail
  closed if the shared rate-limit store is unavailable.

## Reverse-proxy and trusted client IP policy

The login limiter hashes `request.client.host`. Uvicorn and a reverse proxy must
be configured so that the ASGI client address is the resolved peer from the
trusted proxy, not an arbitrary value supplied by the browser.

For a deployment using Uvicorn behind a trusted proxy, explicitly configure:

- `--proxy-headers`
- `--forwarded-allow-ips=<comma-separated trusted proxy IP/CIDR ranges>`

Do not set forwarded-IP trust to `*`. Keep proxy listeners private and restrict
direct public access to Uvicorn. Cloud/load-balancer deployments must use the
platform-equivalent allowlist for its proxy hop.

## Database migration and backup plan

The project has no migration framework or backup procedure. Development startup
creates missing tables, but production startup does not call `create_all`.
Before production data migration:

1. Inventory the existing SQLite schema and data without exposing student
   records.
2. Check foreign-key violations, duplicate attendance entries, orphan
   embeddings, invalid consent state, and timestamp formats.
3. Choose a managed PostgreSQL or equivalent transactional database.
4. Add Alembic and create reviewed, repeatable migrations only after the target
   database and schema owner are approved.
5. Export synthetic fixture data, apply migrations to an isolated copy, run the
   complete backend test suite and an additional referential-integrity report, then
   restore the result into another isolated location.
6. Schedule encrypted backups, define RPO/RTO, restrict database and backup
   access, and test restoration periodically.
7. Preserve a forward and rollback migration plan, and stop writes during
   destructive or irreversible schema changes.

Do not migrate, reset, or delete the existing project database without a
separate reviewed change window and a verified backup.

## Attendance policy

Attendance dates default from a timezone-aware UTC timestamp and are stored as
UTC calendar dates. Explicit dates remain date-only values. SQLite stores
timestamps without timezone metadata, so UTC is normalized before persistence
and API responses include the UTC offset. The existing unique
constraint on student and attendance date is the final duplicate guard; the
service also handles duplicate conflicts. The current schema has no separate
`created_at` or `updated_at` fields for attendance, and this change does not
alter the database schema.
