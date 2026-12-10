# MindTwinn Database Schema

The schema is managed by Alembic. Run `alembic upgrade head` from `backend/` before starting the API. UUID primary keys and JSON columns work with PostgreSQL and SQLite (SQLite stores JSON using its JSON-compatible text representation).

## Tables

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
| `notifications` | User-specific notification content and read state | Belongs to a user |

## Privacy and deletion

Personal records include `user_id` and API repository/service queries scope reads and writes to the authenticated user. Foreign keys use cascading deletion for account-owned information; the optional journal-to-mood relationship uses `SET NULL`. Account deletion is permanent. Back up the production database before migrations and follow the hosting provider's backup and retention policy.

Twin scores and recommendations are derived from self-reported records. A correlation is an association in the recorded sample, not evidence of causation. A new user or sparse data should produce insufficient-data states instead of inferred personal patterns.

For the precise current columns, constraints and indexes, see `backend/app/models/` and the ordered revisions in `backend/alembic/versions/`.
