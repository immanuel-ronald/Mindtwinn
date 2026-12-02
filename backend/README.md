# MindTwin Backend

MindTwin is a FastAPI service for voluntary wellness journaling and behavioral pattern tracking. It is not a medical diagnosis or treatment system.

## Stack

- FastAPI and Pydantic
- SQLAlchemy and PostgreSQL
- Alembic migrations
- JWT authentication with Passlib password hashing
- Heuristic, explainable sentiment and trend analysis

## Run locally

```powershell
cd backend
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
alembic upgrade head
uvicorn app.main:app --reload
```

The example config uses a persistent local SQLite database at `mindtwin_local.db`; Alembic manages its schema. To use PostgreSQL, set `DATABASE_URL` to a reachable PostgreSQL connection string and create the database first. The Compose stack defines a PostgreSQL service. Set a strong `SECRET_KEY` in `.env`; never commit credentials.

Swagger is available at `http://localhost:8000/docs` and ReDoc at `/redoc`.

## Test

```powershell
$env:APP_ENV = "test"
pip install -r requirements-dev.txt
python -m pytest -q
```

## API areas

- `/auth`: signup, login, refresh tokens
- `/users`: current profile
- `/journal`, `/mood`, `/emotions`: wellness inputs
- `/habits`, `/sleep`, `/activities`, `/goals`: behavior and goals
- `/digital-twin`, `/insights`, `/recommendations`: derived wellness data
- `/companion/conversations`: authenticated Companion history and messages
- `/analytics`, `/dashboard`: aggregated views

All user data endpoints require a Bearer JWT and enforce ownership using the authenticated user identity. Journal safety checks provide supportive guidance for high-risk language and do not diagnose conditions.

Companion messages require `AI_API_KEY` and per-message user consent. `AI_PROVIDER=openai-compatible`, `AI_BASE_URL`, and `AI_MODEL` select the server-side provider. Wellness context is excluded unless the user separately opts in. Missing configuration returns `503`; provider failures do not create partial message history.
