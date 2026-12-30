# MindTwinn Project Architecture

## 1. High-Level Architecture

MindTwinn follows a clean, decoupled full-stack architecture separating presentation, RESTful API orchestration, business logic, deterministic AI/ML synthesizers, and persistent storage.

```text
┌────────────────────────────────────────────────────────────────────────┐
│                   React + TypeScript Frontend (Vite)                   │
│  - App Shell & Navigation (Dashboard, Twin, Journal, Mood, Sleep...)   │
│  - ApiClient (JWT token management, error handling, auto-refresh)     │
│  - Reactive UI Components (Charts, Modals, Sliders, Companion)        │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ HTTP / REST (JSON)
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                         FastAPI Backend Layer                          │
│  - CORS & Rate-Limiting Middleware (sliding window IP throttle)        │
│  - Centralized Error Handling & Request Logging                        │
│  - Dependency Injection (get_current_user, get_db)                     │
│  - Modular API Routers (/auth, /dashboard, /journal, /mood, /twin...)  │
└───────────────────┬────────────────────────────────┬───────────────────┘
                    │                                │
                    ▼                                ▼
┌──────────────────────────────────────┐   ┌─────────────────────────────┐
│       Service & Repository Layer      │   │    AI / ML & Twin Engine    │
│  - AuthService & PasswordResetService│   │  - SentimentAnalyzer (NLP)  │
│  - DigitalTwinService & InsightServ. │   │  - BehaviorTrendAnalyzer    │
│  - MoodService & SleepService        │   │  - Pearson Cross-Correlation│
│  - HabitService & GoalService        │   │  - DigitalTwinSynthesizer   │
│  - Repositories (CRUD & aggregations)│   │  - CompanionAIProvider      │
└───────────────────┬──────────────────┘   └──────────────┬──────────────┘
                    │                                     │
                    ▼                                     │
┌─────────────────────────────────────────────────────────┴──────────────┐
│                    SQLAlchemy ORM + Alembic Schema                     │
│  - SQLite (Local Dev with Foreign Key enforcement)                     │
│  - PostgreSQL 16 (Production Deployment)                              │
│  - Models: users, moods, journals, emotions, sleep, habits, goals,      │
│            digital_twins, digital_twin_snapshots, insights,           │
│            recommendations, companion_conversations, messages, reset  │
└────────────────────────────────────────────────────────────────────────┘
```

---

## 2. Frontend Architecture

- **Framework**: React 18 with TypeScript compiled via Vite.
- **State Management**: Clean component state with centralized `api` client (`frontend/src/api/client.ts`) managing localStorage token storage and authorization headers.
- **Views**:
  - `Dashboard`: Consolidated executive overview of today's state, mood bar chart, and recent insights.
  - `Digital Twin`: Dedicated exploration view displaying measured values, calculated statistics, cross-dimension correlation matrix, and snapshot evolution.
  - `Journal`: Rich reflection creation, tag filtering, search, and NLP tone indicator display.
  - `Emotions`: Multi-dimensional check-ins (mood, energy, stress, discrete emotion with intensity).
  - `Sleep`: Restfulness tracking, wake/bedtimes, interruptions, and 30-day summaries.
  - `Habits & Activities`: Frequency-based habit tracker with streaks and categorized physical/mindful activity logs.
  - `Goals`: Target progress tracking with milestone sliders and completion flags.
  - `Companion`: AI conversational companion supporting persistent threads, voice recognition fallback, and selective context injection.
  - `Settings`: User profile, password changes, data export (JSON), and account deletion.

---

## 3. Backend Architecture

- **Framework**: FastAPI with asynchronous route handlers and Pydantic v2 schemas for strict request/response validation.
- **Security & Authorization**:
  - Passwords hashed using standard `bcrypt` via Passlib.
  - JWT tokens signed with `HS256` secret key. Access tokens expire in 60 minutes; refresh tokens expire in 7 days and are strictly confined to `/auth/refresh`.
  - Invalidation of all issued tokens on password reset or password change via `token_version` counter in the `users` table.
  - In-process sliding-window rate limiters protecting `/auth/` and `/auth/password-reset/` endpoints against brute-force attacks.
- **Data Isolation**:
  - Every protected database query filters explicitly by `current_user.id`.
  - Cascading deletes ensure deleting a user cleanly purges all related health records, digital twin snapshots, and conversations.

---

## 4. Digital Twin Data Flow & Processing Engine

```text
[User Logs Record] (Mood, Journal, Sleep, Habit, Activity, Goal)
        │
        ▼
[API Route & Service Layer] ──▶ Database Persistence
        │
        ▼
[DigitalTwinService.refresh_user_twin]
        │
        ├── 1. Compute Lightweight Source Fingerprint (record counts + latest timestamps)
        │      (If fingerprint is unchanged, returns cached Digital Twin state)
        │
        ├── 2. Extract Multidimensional Time-Series:
        │      - Chronological mood, energy, and stress arrays
        │      - Sleep durations, bedtime/wake consistency, and restfulness
        │      - Habit log completion rates and streak continuity
        │      - Physical & mindful activity load (duration * intensity)
        │      - Journal NLP sentiment polarity & emotion keywords
        │
        ├── 3. Statistical Analysis (BehaviorTrendAnalyzer):
        │      - Rolling means and standard deviations (volatility)
        │      - Trajectory directions (improving, declining, stable, insufficient_data)
        │      - Daily series bucketing (pairing matching calendar dates)
        │      - Pearson correlation coefficients (r) across paired dimensions
        │
        ├── 4. Data Coverage & Confidence Assessment:
        │      - Computes active dimension count and sample size
        │      - Classifies status as insufficient_data, emerging, or established
        │
        ├── 5. Explainable Observations & Recommendations:
        │      - InsightEngine creates non-causal association notices
        │      - RecommendationEngine prioritizes actionable wellness advice
        │
        └── 6. Digital Twin Persistence:
               - Updates digital_twins record
               - Appends historical DigitalTwinSnapshot for trend visualization
```

---

## 5. Database Schema Relationships

```mermaid
erDiagram
    users ||--o{ mood_entries : logs
    users ||--o{ emotion_entries : records
    users ||--o{ journal_entries : writes
    users ||--o{ sleep_entries : tracks
    users ||--o{ activity_entries : logs
    users ||--o{ habits : defines
    users ||--o{ habit_logs : completes
    habits ||--o{ habit_logs : tracks
    users ||--o{ goals : sets
    users ||--o| digital_twins : owns
    digital_twins ||--o{ digital_twin_snapshots : snapshots
    users ||--o{ insights : receives
    users ||--o{ recommendations : receives
    users ||--o{ companion_conversations : holds
    companion_conversations ||--o{ companion_messages : contains
    users ||--o{ password_reset_tokens : requests
```

The schema is managed by Alembic. Run `alembic upgrade head` from `backend/` before starting the API. UUID primary keys and JSON columns work with PostgreSQL and SQLite (SQLite stores JSON using its JSON-compatible text representation).

### Table reference

| Table | Purpose | Ownership and relationships |
|---|---|---|
| `users` | Account identity, password hash, token version, timezone, profile, wellness and notification preferences | Parent of all personal records; email is unique and indexed |
| `mood_entries` | Mood, energy and stress scores, notes, tags, timestamp | Belongs to a user; user and timestamp indexed |
| `emotion_entries` | Emotion label, intensity and note | Belongs to a user |
| `journal_entries` | Reflection text, title, tags, sentiment analysis and privacy flag | Belongs to a user; optional mood link becomes null when that mood is removed |
| `sleep_entries` | Duration, quality, bedtime, wake time, interruptions and note | Belongs to a user; user and creation time indexed |
| `habits` | Habit definition, frequency, target and active state | Belongs to a user; parent of habit logs |
| `habit_logs` | Completion state, date and note | Belongs to a user and habit; deleted with either parent |
| `activity_entries` | Activity type, category, duration, intensity and occurrence time | Belongs to a user; user and occurrence time indexed |
| `goals` | Goal definition, target/current values, dates and completion state | Belongs to a user |
| `digital_twins` | Latest calculated wellness dimensions and metadata | One per user (unique user key) |
| `digital_twin_snapshots` | Historical calculated wellness values and emotion distribution | Belongs to a user and Twin; indexed by Twin, user and timestamp |
| `insights` | Generated, categorized observations and confidence | Belongs to a user |
| `recommendations` | Suggested actions, rationale, category and priority | Belongs to a user |
| `companion_conversations` | Conversation title and timestamps | Belongs to a user; parent of messages |
| `companion_messages` | User/assistant message, provider consent and context-sharing flags | Belongs to user and conversation; role and content length constrained |
| `password_reset_tokens` | Hashed, expiring, single-use reset token state | Belongs to a user; cascading deletion |
| `goal_progress_entries` | Recorded changes to goal progress | Belongs to a goal |
| `companion_memory_notes` | User-authored memory notes | Belongs to a user |
| `personal_memory_vectors` | Vectors for consented personal records | Scoped to a user and source record |
| `wellness_knowledge_indexes` | Versioned public knowledge index | Shared catalog with no personal records |
| `revoked_sessions` | Revoked session identifiers and expiry | Belongs to a user |
| `notifications` | User-specific notification content and read state | Belongs to a user |

### Privacy and deletion

Personal records include `user_id` and API repository/service queries scope reads and writes to the authenticated user. Foreign keys use cascading deletion for account-owned information; the optional journal-to-mood relationship uses `SET NULL`. Account deletion is permanent. Back up the production database before migrations and follow the hosting provider's backup and retention policy.

See the [models](backend/app/models/) and [Alembic revisions](backend/alembic/versions/) for precise columns, constraints, and indexes.

## Advanced Companion and evaluation

The public catalog lives in `ai/wellness_knowledge.py`. Each entry carries source and review metadata. A content fingerprint selects a PostgreSQL or SQLite index row with one passage per editorial paragraph. The retriever combines term overlap with local character n-gram vector similarity. The public corpus has its own index. Catalog updates build a new index on first use. Retrieval sends bounded passages with citation IDs, and the backend resolves those IDs to the catalog URLs.

`companion_agent.py` selects bounded read-only operations from the prompt and sharing controls. It searches public knowledge, retrieves authorised personal history, filters recent wellness context by relevance, and constructs deterministic aggregate summaries when requested. The provider receives quoted data and no database tool or mutation capability. A local phrase and similarity check can route serious distress to a support response. Public resources are source-checked summaries and independent professional review is tracked separately.

Long-term retrieval queries live, user-owned records. Users can preview matches, correct the original records, or manage independent memory notes. Personal vectors are indexed separately per user with consent. Clearing memory removes notes and vectors and excludes earlier records. Earlier context-bearing assistant replies remain visible in history and are excluded from subsequent prompts so they cannot reintroduce deleted source material.

The report engine computes UTC date-range statistics, prior-period comparisons, associations with paired dates, and goal updates recorded after the migration. Journal themes use user-entered tags and require an explicit report opt-in. AI interpretation is separate and receives aggregate data. The report can be printed or saved as PDF from the browser.

Login issues a session ID shared by the access and refresh JWTs. Explicit logout revokes that session on the server. Legacy tokens without a session ID use the existing account token version for revocation. A failed revocation clears the browser credentials and tells the user that server-side revocation could not be confirmed.

Run `alembic upgrade head` before starting this version. See [AI evaluation results](AI_EVALUATION_REPORT.md) and the [deployment guide](DEPLOYMENT_GUIDE.md).

## Knowledge, personal memory, and versioned Twin windows

Run `alembic upgrade head` with the selected backend database before starting this version. From the repository root, `python backend/ingest_wellness.py` ingests the shipped catalog and `--rebuild` regenerates its vectors. Catalog entries are curated original summaries, not scraped source pages. The index fingerprint includes document metadata and chunk settings. Retrieval accepts topic and organisation filters and combines lexical overlap with cosine similarity over local sparse character n-gram vectors. Both SQLite and PostgreSQL store the vectors as JSON. Settings are `WELLNESS_CHUNK_TOKENS` (400), `WELLNESS_CHUNK_OVERLAP` (48), `WELLNESS_TOP_K` (3), and `WELLNESS_SIMILARITY_THRESHOLD` (0.16). Chunk sizes approximate tokens using words and punctuation. Short source summaries remain short.

Companion has three memory layers. Recent chat uses the latest consented turns and a bounded prompt budget. Episodic recall queries the user's current SQL records with topic relevance and optional explicit dates, date ranges or month filters. Semantic memory uses user-authored, editable notes. Personal search vectors contain a source key, content digest, vector and timestamps. Text stays in the original record. Provider prompts omit internal source IDs and past responses that included retrieved private context. Consent revocation removes the vector cache, and ORM writes invalidate vectors when their source changes. SQL foreign keys remove personal vectors on account deletion. Historical Twin questions use recalculated records and observations rather than prior model interpretations.

Digital Twin compares 7-, 30-, and 90-day UTC windows with the immediately preceding windows of equal length. Each measure includes its recorded-day count and coverage. Window associations require ten paired days, report paired dates, and exclude constant or missing values. Goal change uses saved updates for stable numeric targets. Versioned snapshots retain the calculated windows. An edit or deletion conservatively invalidates older snapshots for that user, while additions allow still-valid historical snapshots to remain. Unsupported legacy snapshots are retained in storage and excluded from active analytics.

The Groq provider uses the existing authentication and consent flow. It receives bounded, quoted context and curated source IDs. The postprocessor resolves source IDs and applies a conservative numerical check to explicit claims about the user's records. A local layer combines direct phrase checks with similarity to representative distress expressions. These checks provide scoped safety controls, and the [evaluation report](AI_EVALUATION_REPORT.md) records the measured results and limits.

### Local wellness embeddings

The Companion defaults to local MiniLM plus character and keyword retrieval when the optional model is available. The pinned, quantised ONNX model runs on CPU. Model identity and catalog settings are part of the persistent index version. The backend uses character and keyword retrieval when local inference is unavailable. Existing SQL tables store the dense vectors alongside character vectors.

From the repository root, using the backend Python environment:

    python -m pip install -r backend/requirements-embeddings.txt
    python backend/fetch_wellness_model.py
    python backend/ingest_wellness.py --rebuild
    python backend/evaluate_wellness.py --show-failures

The fetch script verifies the pinned downloads. Runtime inference requires no model download and sends no text to an embedding provider. The supplied model artifact targets AVX2. Set WELLNESS_EMBEDDING_DIR to a directory containing the verified files, or use off to select fallback. WELLNESS_DENSE_THRESHOLD, WELLNESS_SIMILARITY_THRESHOLD, WELLNESS_TOP_K, WELLNESS_CHUNK_TOKENS and WELLNESS_CHUNK_OVERLAP control knowledge retrieval. A model change builds a new index version. Restart the backend after updating embedding configuration.

Personal candidates are filtered by owner, consent and any requested dates before local embedding. Dense and character vectors are regenerated on demand as the model or content changes. Correction, deletion and revocation use the existing SQL lifecycle hooks. Dense retrieval examines the newest 300 and oldest 100 records per text-bearing source type and merges lexical matches. Records in the middle of very large histories can be missed. The Companion receives at most six compact historical matches when authorised.

The personal dense threshold defaults to 0.32 and is configurable through WELLNESS_MEMORY_DENSE_THRESHOLD.
