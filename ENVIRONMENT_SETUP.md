# Environment Setup

Copy `backend/.env.example` to `backend/.env` and `frontend/.env.example` to `frontend/.env` for local development. These files are ignored by Git. Never put backend secrets in a `VITE_*` variable: Vite embeds those values in public frontend assets.

## Backend variables

| Variable | Required | Description / safe example |
|---|---|---|
| `APP_ENV` | Yes in deployment | `development`, `test`, or `production` |
| `DATABASE_URL` | Yes in deployment | `sqlite:///./mindtwin_local.db` locally; PostgreSQL form `postgresql+psycopg2://USER:PASSWORD@HOST:5432/DB` in deployment. URL-encode special characters in credentials. |
| `SECRET_KEY` | Yes in deployment | Long random secret used to sign JWTs. Generate one with a password manager or `python -c "import secrets; print(secrets.token_urlsafe(48))"`. Production rejects the development fallback. |
| `ALGORITHM` | No | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | No | `60` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | No | `7` |
| `CORS_ORIGINS` | Yes in deployment | Comma-separated exact frontend origins, e.g. `https://app.example.com`; no trailing paths. |
| `FRONTEND_BASE_URL` | Yes for reset links | Public app origin, e.g. `https://app.example.com` |
| `PASSWORD_RESET_EXPIRE_MINUTES` | No | `30` |
| `SMTP_HOST` | Yes in production | SMTP hostname; leave unset for local development. |
| `SMTP_PORT` | Yes in production | Usually `587` for STARTTLS or `465` for implicit TLS. |
| `SMTP_USERNAME` / `SMTP_PASSWORD` | Provider-dependent | Set both for authenticated SMTP; store credentials only in backend hosting secrets. |
| `SMTP_FROM_EMAIL` | Yes in production | Verified sender address. |
| `SMTP_USE_SSL` | No | `false` for STARTTLS, `true` for implicit TLS; defaults to `false`. |
| `SMTP_STARTTLS` | No | `true` for STARTTLS; set `false` when using implicit TLS. |
| `SMTP_TIMEOUT_SECONDS` | No | SMTP connection timeout; defaults to `15`. |
| `AI_PROVIDER` | For Companion | `openai-compatible` |
| `AI_API_KEY` | For live AI replies | Provider API key, held only by the backend. Empty means Companion replies report provider unavailable. |
| `AI_BASE_URL` | No | OpenAI-compatible chat completions endpoint; default is the OpenAI endpoint. |
| `AI_MODEL` | No | `gpt-4o-mini` or a model enabled for the configured provider. |

The Companion requires explicit consent for each provider-bound message. Sharing recent wellness records is separately opt-in. Do not enable AI in production until you have reviewed provider terms and privacy obligations for your use.

Production startup requires PostgreSQL, an HTTPS frontend URL and CORS origins, a non-default signing secret, and working SMTP transport configuration. Use exactly one SMTP encryption mode; production will refuse to start if mail delivery could not be configured securely.

## Frontend variable

| Variable | Required | Description / safe example |
|---|---|---|
| `VITE_API_URL` | Yes in deployment | Public API origin, e.g. `https://api.example.com`; local default `http://localhost:8000`. |

## Local start

```powershell
Copy-Item backend/.env.example backend/.env
Copy-Item frontend/.env.example frontend/.env
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt -r requirements-dev.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

In a second terminal:

```powershell
cd frontend
npm ci
npm run dev
```

The API schema is at `http://localhost:8000/docs`; health check is `http://localhost:8000/health`.

## Companion, reports and recovery verification

- For local AI, set `AI_API_KEY` in `backend/.env`. Keep `AI_PROVIDER=openai-compatible` and set `AI_BASE_URL` and `AI_MODEL` to values supported by the selected provider. For Compose, put these settings in the private `deployment/.env` and recreate the API container. Check the authenticated `GET /companion/status` and send a synthetic test message. Each message requires consent. Keep AI credentials server-side.
- Companion memory is off by default. Enabling it makes historical retrieval available. Sharing it still requires a separate opt-in on each message. Clearing memory excludes older records and turns from future Companion context while leaving the original records accessible in the application. The provider's retention policy governs information already sent.
- Password recovery requires a verified `SMTP_FROM_EMAIL`, `SMTP_HOST`, a suitable `SMTP_PORT`, and `FRONTEND_BASE_URL`. Enable STARTTLS on port 587 or implicit TLS on port 465 as required by the provider. Set `SMTP_USERNAME` and `SMTP_PASSWORD` together if the relay requires authentication. Register a synthetic account at an inbox you control, request a reset, and check delivery, link reuse, and sign-in after the reset.
- For Compose PostgreSQL, use a random URL-safe `POSTGRES_PASSWORD`, a strong `SECRET_KEY`, and HTTPS origin settings in `deployment/.env`. For managed PostgreSQL set `DATABASE_URL` with URL-encoded credentials. Run `alembic upgrade head` on a backup or staging copy before upgrading an existing database. The Compose volume is `mindtwin-db`. To test persistence, restart the stack without removing volumes and sign in to confirm the synthetic records and chats are still there.

The knowledge base stores short original summaries and links to source material. NHS guidance contains public sector information licensed under the [Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/). WHO, NIMH and research references are linked with their respective publisher attribution. Reports label recorded statistics, rule-selected suggestions and optional AI interpretation separately.
