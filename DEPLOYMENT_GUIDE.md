# Deployment Guide

MindTwinn is prepared for a separately hosted FastAPI API, managed PostgreSQL database, and static React frontend. No public deployment or paid resource is created by this repository.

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

From `deployment/`, create a private `.env` containing strong random `SECRET_KEY` and `POSTGRES_PASSWORD`, production HTTPS values for `CORS_ORIGINS`, `FRONTEND_BASE_URL`, and `VITE_API_URL`, and the SMTP settings above. The Compose file passes these values into the API and refuses unsafe fallback secrets. Then run:

```sh
docker compose up --build
```

Compose exposes the frontend at port 8080 and API at port 8000 and persists PostgreSQL in a named volume. Back up the volume and restrict database exposure in production.

## 4. Release verification

Run backend tests and Alembic migration checks, then `npm test` and `npm run build` from `frontend/`. Smoke-test signup/login, password reset delivery, CRUD and ownership isolation, `/health`, Twin analytics on sparse and populated records, and Companion status. Without `AI_API_KEY`, Companion provider calls are intentionally unavailable (503); other modules remain usable. Verify reset-email delivery with the configured SMTP account before relying on password recovery.

## Operational notes

- Keep secrets in the platform's secret manager, never in source control or frontend build variables.
- Configure TLS at the hosting platform and use exact HTTPS origins for CORS and reset links.
- Plan database backups, retention, monitoring, and a rollback procedure before launch.
- SQLite is useful for local development; use PostgreSQL for a multi-instance production API.
- MindTwinn is a wellness awareness tool, not a diagnostic or treatment service.
