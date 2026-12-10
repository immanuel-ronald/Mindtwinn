# MindTwinn

For setup, see [ENVIRONMENT_SETUP.md](ENVIRONMENT_SETUP.md); for hosted releases, see [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md). The persistence model is summarized in [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md), while [PROJECT_ARCHITECTURE.md](PROJECT_ARCHITECTURE.md), [API_DOCUMENTATION.md](API_DOCUMENTATION.md), and [IMPLEMENTATION_STATUS.md](IMPLEMENTATION_STATUS.md) describe the system and its verified state.

**AI-Powered Personal Wellness Monitoring and Digital Twin Platform**

MindTwinn is a comprehensive personal wellness ecosystem that collects voluntary, self-reported observations across multiple dimensions of everyday life (mood, sleep, physical/mindful activity, habits, goals, and reflections), calculates explainable patterns and mathematical correlations, and maintains an evolving, continuously updated personal Digital Twin representation.

MindTwinn is designed for personal awareness, self-reflection, and healthy behavioral development. **It does not claim to diagnose, treat, or prevent clinical, medical, or psychiatric conditions.**

---

## 1. Problem Statement & Objectives

Modern wellness applications often suffer from two extremes: either they are fragmented single-purpose trackers (only sleep, only habits, or only calorie counting) that fail to connect the dots across life dimensions, or they are black-box "AI coaches" that present fabricated diagnoses and unsubstantiated advice without user control.

MindTwinn solves this by:
1. **Unifying Multidimensional Wellness Data**: Bringing daily reflections, emotional signals, sleep quality, habit adherence, and physical/mindful activities into one secure, user-isolated profile.
2. **Grounded Digital Twin Intelligence**: Computing real statistical metrics (rolling moving averages, volatility, sleep consistency indices, Pearson cross-dimension correlations) and clearly distinguishing measured facts from mathematical trends and AI-assisted interpretations.
3. **Privacy & Consent First**: Explicit opt-in for AI interactions, separate voluntary consent for sharing minimal wellness context with the Companion, rate-limited single-use password resets, and one-click full data export (JSON) and account deletion.

---

## 2. Key Features

- **Authentication & Security**:
  - Secure signup, login, refresh token rotation, and password reset flow via cryptographic single-use expiring tokens.
  - User password change endpoint (`/auth/change-password`) with automatic invalidation of existing JWT sessions via `token_version`.
  - Rate limiting on authentication and password reset routes.
  - Strict user-level isolation across all database queries.
- **Personal Dashboard**:
  - Real-time Digital Twin summary with mood, energy, stress, and sleep consistency scores.
  - 7-day chronological mood trend bar chart.
  - 30-day sleep and activity summaries.
  - Habit streaks, goal milestones, and explainable personalized recommendations.
  - Thoughtful empty states for newly registered accounts.
- **Personal Journal**:
  - Create, search, filter, edit, and delete reflections.
  - NLP Sentiment Analysis module extracting sentiment polarity (positive, neutral, negative), compound scores (-1.0 to +1.0), and keyword-based emotion signals.
  - Text-level safety screening detecting distress signals and offering immediate support resources.
- **Mood & Emotion Tracking**:
  - Sliders for mood score (1–10), energy level (1–10), stress level (1–10), and contextual notes.
  - Granular emotion picker (happy, calm, neutral, grateful, motivated, tired, anxious, sad, stressed, overwhelmed) with intensity rating (1–10).
  - Historical check-in feed and 30-day aggregate statistics.
- **Sleep Tracking**:
  - Track bedtime, wake-up time, duration, sleep quality (1–10), awakenings/interruptions, and context notes.
  - 30-day sleep metrics (average duration, quality, schedule consistency score).
  - Cross-dimension analysis pairing sleep duration with subsequent mood scores.
- **Habits & Activity Monitoring**:
  - Habit tracking with configurable frequency (daily, weekly, monthly), target counts, daily completion logging, and streak calculation.
  - Activity monitoring categorized by type (cardio, strength, flexibility/yoga, mindful/meditation, walking, sports, general), duration in minutes, intensity (1–10), and notes.
- **Goals & Progress**:
  - Personal wellness milestones with title, description, target values, start/end dates, progress percentage, completion toggle, and increment controls.
- **Evolving Digital Twin Engine**:
  - Continuous synthesis from user-owned records without unnecessary recalculation (using lightweight aggregate fingerprinting).
  - Explicit three-tier breakdown:
    1. *Measured Information* (actual counts and averages).
    2. *Calculated Statistics* (rolling averages, volatility, sleep consistency, habit consistency, and Pearson cross-dimension correlations).
    3. *AI Interpretations* (grounded, non-clinical explanations acknowledging sample sizes).
  - Snapshot timeline tracking historical shifts in your Digital Twin baseline over time.
- **AI Companion**:
  - Conversational interface powered by server-side OpenAI-compatible provider (`AI_PROVIDER`, `AI_BASE_URL`, `AI_MODEL`, `AI_API_KEY`).
  - Strict privacy: explicit consent required per message; optional toggle to include bounded, recent wellness records as context.
  - Speech recognition fallback with inline transcript editing.
  - One-click "Save conversation as private journal entry".
- **Settings & Data Ownership**:
  - Profile customization (name, timezone, birthdate).
  - AI consent toggles and context-sharing preferences.
  - Full personal wellness data export as structured JSON (`/users/me/export`).
  - Permanent account deletion with database cascade.

---

## 3. Technology Stack

- **Backend**: Python 3.12+ / 3.13, FastAPI, SQLAlchemy 2.0, Alembic, Pydantic v2, Passlib (bcrypt), Python-Jose (JWT), NumPy, Pandas, SciPy.
- **Database**: SQLite (local development with `PRAGMA foreign_keys=ON`) / PostgreSQL 16 (production deployment ready).
- **Frontend**: React 18, TypeScript, Vite, Vanilla CSS with CSS custom properties (responsive, accessible, no bloated component frameworks).
- **Testing**: Pytest, Vitest, Testing Library.
- **Deployment**: Docker, Docker Compose, Nginx.

---

## 4. Local Setup Instructions

### Prerequisites
- Python 3.12+ (or 3.13)
- Node.js 18+ and npm
- (Optional) Docker for containerized run

### Backend Setup
```powershell
# 1. Navigate to backend directory
cd backend

# 2. Activate Python environment or create one
python -m venv .venv
.venv\Scripts\Activate.ps1

# 3. Install dependencies
pip install -r requirements.txt

# 4. Copy environment configuration
Copy-Item .env.example .env

# 5. Run database migrations
alembic upgrade head

# 6. Start the FastAPI development server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```
API docs will be available at `http://127.0.0.1:8000/docs`.

### Frontend Setup
```powershell
# 1. Navigate to frontend directory
cd frontend

# 2. Install dependencies
npm install

# 3. Copy environment configuration
Copy-Item .env.example .env

# 4. Start the Vite development server
npm run dev
```
The application will open at `http://localhost:5173`.

---

## 5. Environment Configuration

### `backend/.env`
| Variable | Description | Default / Example |
|---|---|---|
| `DATABASE_URL` | Database connection string | `sqlite:///./mindtwin_local.db` (or `postgresql+psycopg2://mindtwin:pass@localhost:5432/mindtwin`) |
| `APP_ENV` | Application environment (`development`, `production`, `test`) | `development` |
| `SECRET_KEY` | Cryptographic secret for signing JWTs | *Must be configured in production* |
| `ALGORITHM` | JWT signing algorithm | `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | Access token lifetime | `60` |
| `REFRESH_TOKEN_EXPIRE_DAYS` | Refresh token lifetime | `7` |
| `FRONTEND_BASE_URL` | Trusted origin used in password reset email links | `http://localhost:5173` |
| `PASSWORD_RESET_EXPIRE_MINUTES` | Password reset link expiration | `30` |
| `SMTP_HOST` | SMTP server host for sending password reset emails | `localhost` |
| `SMTP_PORT` | SMTP port | `1025` (local mail catcher); `587` for STARTTLS in production |
| `SMTP_USERNAME` / `SMTP_PASSWORD` | SMTP authentication credentials | Optional; required together when the provider requires authentication |
| `SMTP_FROM_EMAIL` | Sender email address | `mindtwin@localhost` |
| `SMTP_USE_SSL` / `SMTP_STARTTLS` | SMTP encryption mode | `false` / `false` for the local example; use exactly one secure mode in production |
| `SMTP_TIMEOUT_SECONDS` | SMTP connection timeout | `15` |
| `CORS_ORIGINS` | Permitted frontend origins | `http://localhost:3000,http://localhost:5173,http://127.0.0.1:5173` |
| `AI_PROVIDER` | AI provider type | `openai-compatible` |
| `AI_BASE_URL` | Provider chat completions URL | `https://api.openai.com/v1/chat/completions` |
| `AI_MODEL` | AI model name | `gpt-4o-mini` |
| `AI_API_KEY` | Server-side AI provider API key | *Optional / provider-specific* |

Production startup requires PostgreSQL, HTTPS frontend/CORS origins, a non-default `SECRET_KEY`, and configured SMTP delivery. See [DEPLOYMENT_GUIDE.md](DEPLOYMENT_GUIDE.md) for provider and deployment configuration.

---

## 6. Testing

### Run Backend Test Suite
```powershell
cd backend
python -m pytest -v
```
All 31 unit, integration, persistence, and security tests will execute.

### Run Frontend Test Suite & Production Build
```powershell
cd frontend
npm test -- --run
npm run build
```

---

## 7. Containerized Production Deployment

MindTwinn is container-ready with a multi-stage Docker setup and Compose configuration:

```powershell
# From the project root:
docker compose -f deployment/docker-compose.yml up --build
```
- Frontend: Served via Nginx reverse-proxy on port `8080`.
- Backend: FastAPI served via Uvicorn on port `8000`.
- Database: PostgreSQL 16 container with persistent volume.