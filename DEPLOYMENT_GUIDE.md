# Deployment Guide

MindTwinn is prepared for a separately hosted FastAPI API, managed PostgreSQL database, and static React frontend. No public deployment or paid resource is created by this repository.

## Local configuration

Follow the [local setup in the README](README.md#4-local-setup-instructions). The backend and frontend each have their own environment file. Keep provider keys, database credentials, and SMTP credentials on the backend. Vite embeds `VITE_*` settings in the frontend build.

Use a random signing secret. For PowerShell with Python installed, generate one with `python -c "import secrets; print(secrets.token_urlsafe(48))"`. For a managed PostgreSQL connection string, URL-encode special characters in credentials. Use the exact frontend origins in CORS and set the frontend origin separately for password reset links.

## 1. Provision PostgreSQL and backend

Deploy the repository's `backend/Dockerfile` with the repository root as build context. Configure these backend secrets/environment values in the host dashboard:

- `APP_ENV=production`
- `DATABASE_URL=postgresql+psycopg2://...` (managed PostgreSQL connection string; use the provider's internal/private URL where available)
- `SECRET_KEY` (long random secret; never reuse the example value)
- `CORS_ORIGINS=https://YOUR-FRONTEND-DOMAIN`
- `FRONTEND_BASE_URL=https://YOUR-FRONTEND-DOMAIN`
- `SMTP_HOST`, `SMTP_PORT`, `SMTP_FROM_EMAIL`, and either STARTTLS (`SMTP_STARTTLS=true`, `SMTP_USE_SSL=false`) or implicit TLS (`SMTP_USE_SSL=true`, `SMTP_STARTTLS=false`)
- `SMTP_USERNAME` and `SMTP_PASSWORD` together when the provider requires authentication
- `SMTP_TIMEOUT_SECONDS` (optional; defaults to 15)
- `AI_API_KEY` only if enabling live Companion responses; optionally set `AI_BASE_URL`, `AI_MODEL`, and `AI_PROVIDER=openai-compatible`

The API validates production secrets, PostgreSQL, HTTPS origins, and SMTP configuration at startup; it will fail fast rather than silently run without password-reset email delivery. The container runs `alembic upgrade head` before Uvicorn and binds to the host-provided `PORT` (default 8000). Configure a health check at `/health`. Verify logs and health before enabling traffic. Take a database backup before upgrading an existing installation; migrations should be reviewed and applied against a staging copy first.

## 2. Deploy the frontend

Deploy `frontend/` using the host's static-site workflow or the repository's Dockerfile. Set build-time `VITE_API_URL=https://YOUR-API-DOMAIN` (no trailing slash). Add the frontend domain to backend `CORS_ORIGINS`. The Nginx config serves `index.html` for client-side routes.

## 3. Docker Compose local/staging stack

From `deployment/`, create a private `.env` containing strong random `SECRET_KEY` and `POSTGRES_PASSWORD`, production HTTPS values for `CORS_ORIGINS`, `FRONTEND_BASE_URL`, and `VITE_API_URL`, and the SMTP settings above. Generate the Compose database password with URL-safe characters because Compose interpolates it into a connection URL. Configure a TLS reverse proxy for both HTTPS origins. Then run:

```sh
docker compose config --quiet
docker compose up --build --wait
```

Compose binds the frontend at port 8080 and API at port 8000 on loopback for a host reverse proxy. PostgreSQL is reachable on the Compose network and persists in a named volume.

Set the build argument `ENABLE_LOCAL_EMBEDDINGS=true` on an AVX2-capable x86 host to install the pinned optional inference dependencies and verify the MiniLM assets during the image build. Compose reads the same flag from its environment. The image defaults to character retrieval. Verify the selected mode on staging before evaluating Companion recall.

## Repository handoff

Git tracks local SQLite databases, a backup, and SQLite sidecar files. The build context excludes these files. Before sharing the source or repository history, review these artifacts privately and prepare a source export with synthetic data only. Ignore rules cover future untracked database artifacts.

## 4. Release verification

Run backend tests and Alembic migration checks, then `npm test` and `npm run build` from `frontend/`. Smoke-test signup/login, password reset delivery, CRUD and ownership isolation, `/health`, Twin analytics on sparse and populated records, and Companion status. Without `AI_API_KEY`, Companion provider calls are intentionally unavailable (503); other modules remain usable. Verify reset-email delivery with the configured SMTP account before relying on password recovery.

For recovery verification, request a reset for a synthetic account at an inbox you control. Check the destination link, sign in with the new password, and confirm the link can only be used once. To verify persistence, restart the staging stack with its existing volume and confirm the synthetic records and conversations are still accessible.

## Operational notes

- Keep secrets in the platform's secret manager, never in source control or frontend build variables.
- Configure TLS at the hosting platform and use exact HTTPS origins for CORS and reset links.
- Plan database backups, retention, monitoring, and a rollback procedure before launch.
- SQLite is useful for local development; use PostgreSQL for a multi-instance production API.
- MindTwinn is a wellness awareness tool, not a diagnostic or treatment service.

## PostgreSQL backup and restore drill

Choose backup frequency and retention from the deployment's recovery point and recovery time requirements. Store encrypted backups outside the application host and restrict restore access. The Compose named volume provides persistence across container replacement. Keep a separate backup for volume or host loss.

Use PostgreSQL client tools compatible with the server. Configure the source and restore endpoints through the platform secret manager or a private PostgreSQL service file. In the example, `mindtwinn-production` is the backup source and `mindtwinn-restore-drill` points to a fresh, isolated database.

```sh
pg_dump --dbname="service=mindtwinn-production" --format=custom --file="mindtwinn.dump"
pg_restore --list mindtwinn.dump
pg_restore --exit-on-error --no-owner --no-privileges --dbname="service=mindtwinn-restore-drill" mindtwinn.dump
```

A successful archive listing checks readability. To verify recovery, restore an archive to staging, check the Alembic revision, then test sign-in, record and chat retrieval, and cross-user isolation with staging test accounts. Record the time to restore and keep the restore target private. For managed point-in-time recovery, test the host's separate restore workflow as well.

Monitor PostgreSQL connections, disk usage, backup failures, and API latency. The API checks pooled PostgreSQL connections before reuse so a database restart can recover without reusing a stale connection. Tune pool limits against the host's connection budget before adding API replicas.

## Check the full stack in private staging

For an existing local staging stack, open [the staging frontend](https://localhost:18443/) in a browser that trusts its localhost certificate. Use a staging account with synthetic data. Click **Open journal** on the Overview, save a reflection with a distinctive title, and check that it appears in Journal Archives.

In PowerShell, stream the API logs and look for a journal creation with HTTP status 201.

```powershell
wsl -d Ubuntu-22.04 -- docker logs --tail 30 -f mindtwinn_private_api_1
```

In another terminal, open PostgreSQL with read-only transactions and check the latest titles and record IDs.

```powershell
wsl -d Ubuntu-22.04 -- docker exec -it -e PGOPTIONS=-cdefault_transaction_read_only=on mindtwinn_private_db_1 psql -X -U mindtwin -d mindtwin
```

```sql
SELECT created_at, id, title
FROM journal_entries
ORDER BY created_at DESC
LIMIT 8
\watch 3
```

The query refreshes every three seconds. Press Ctrl+C to stop the refresh. Staging uses a separate account database, and reset requests for a registered staging address go to the [local Mailpit inbox](http://127.0.0.1:18025/).
