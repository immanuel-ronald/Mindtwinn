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
