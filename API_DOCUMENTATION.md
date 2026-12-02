# MindTwinn API Documentation

Base URL: `http://localhost:8000` (or configured production host)

All protected endpoints require an `Authorization: Bearer <access_token>` header.

---

## 1. Authentication Endpoints

### Register User
- **Endpoint**: `POST /auth/signup`
- **Request**:
  ```json
  {
    "full_name": "Jane Doe",
    "email": "jane@example.com",
    "password": "Password123!"
  }
  ```
- **Response** (`201 Created`):
  ```json
  {
    "id": "123e4567-e89b-12d3-a456-426614174000",
    "full_name": "Jane Doe",
    "email": "jane@example.com",
    "timezone": "UTC",
    "date_of_birth": null,
    "wellness_preferences": {},
    "notification_preferences": {}
  }
  ```

### Login
- **Endpoint**: `POST /auth/login`
- **Request**:
  ```json
  {
    "email": "jane@example.com",
    "password": "Password123!"
  }
  ```
- **Response** (`200 OK`):
  ```json
  {
    "access_token": "eyJhbGciOi...",
    "token_type": "bearer",
    "refresh_token": "eyJhbGciOi..."
  }
  ```

### Refresh Token
- **Endpoint**: `POST /auth/refresh`
- **Request**:
  ```json
  {
    "refresh_token": "eyJhbGciOi..."
  }
  ```
- **Response** (`200 OK`): Returns new access and refresh tokens.

### Change Password
- **Endpoint**: `POST /auth/change-password` *(Protected)*
- **Request**:
  ```json
  {
    "current_password": "Password123!",
    "new_password": "NewBetterPassword456!"
  }
  ```
- **Response** (`200 OK`): Returns updated tokens; previous tokens are revoked.

### Request Password Reset
- **Endpoint**: `POST /auth/password-reset/request` *(Rate-limited: 5 per IP per hour)*
- **Request**:
  ```json
  {
    "email": "jane@example.com"
  }
  ```
- **Response** (`200 OK`): Generic response protecting account enumeration.

### Confirm Password Reset
- **Endpoint**: `POST /auth/password-reset/confirm` *(Rate-limited: 10 per IP per 15 min)*
- **Request**:
  ```json
  {
    "token": "raw_urlsafe_token_string",
    "new_password": "NewBetterPassword456!"
  }
  ```

---

## 2. User & Settings Endpoints

- `GET /users/me`: Retrieve current user profile.
- `PATCH /users/me`: Update full name, timezone, date of birth, or wellness preferences.
- `GET /users/me/export`: Download complete user history in structured JSON.
- `DELETE /users/me`: Permanently delete account and all cascading records (`204 No Content`).

---

## 3. Dashboard & Analytics Endpoints

- `GET /dashboard`: Aggregated personal wellness overview (Twin state, recent moods, sleep summary, habit completion, goal progress, recent reflections, insights, recommendations).
- `GET /analytics/digital-twin`: Detailed behavioral synthesis profile with measured statistics, calculated trends, cross-dimension correlations, and interpretations.
- `GET /analytics/trends?days=30`: 30-day chronological daily time series and Pearson cross-dimension correlations.
- `GET /digital-twin/history`: Historical snapshot timeline.

---

## 4. Wellness Domain Endpoints

### Journal
- `POST /journal`: Create a reflection (`title`, `content`, `tags`, `is_private`). Text is analyzed for sentiment.
- `GET /journal?skip=0&limit=50`: List user reflections.
- `GET /journal/search?q=query&tag=tag`: Search reflections.
- `PATCH /journal/{id}`: Update title, content, or tags.
- `DELETE /journal/{id}`: Delete reflection (`204 No Content`).

### Mood & Emotions
- `POST /mood`: Log mood entry (`mood_score` 1-10, `energy_level` 1-10, `stress_level` 1-10, `note`, `tags`).
- `GET /mood`: List mood entries.
- `PUT /mood/{id}`: Update mood check-in.
- `DELETE /mood/{id}`: Delete mood check-in (`204 No Content`).
- `GET /mood/stats?days=30`: Aggregated mood statistics.
- `POST /emotions`: Record emotion entry (`label`, `intensity` 1-10, `note`).
- `GET /emotions`: List emotion entries.
- `DELETE /emotions/{id}`: Delete emotion entry (`204 No Content`).

### Sleep
- `POST /sleep`: Log sleep (`sleep_duration_hours`, `sleep_quality`, `bedtime`, `wake_time`, `interruptions`, `note`).
- `GET /sleep`: List sleep entries.
- `PATCH /sleep/{id}`: Update sleep entry.
- `DELETE /sleep/{id}`: Delete sleep entry (`204 No Content`).
- `GET /sleep/summary?days=30`: Sleep summary metrics.

### Habits & Activities
- `POST /habits`: Create habit (`name`, `target_frequency`, `target_count`).
- `GET /habits`: List user habits.
- `PATCH /habits/{id}`: Update habit.
- `DELETE /habits/{id}`: Delete habit (`204 No Content`).
- `POST /habits/{id}/logs`: Log habit completion (`completed`, `logged_on`).
- `GET /habits/summary`: Streaks and completion percentages.
- `POST /activities`: Log activity (`activity_type`, `category`, `duration_minutes`, `intensity`, `occurred_at`, `note`).
- `GET /activities`: List activities.
- `PATCH /activities/{id}`: Update activity.
- `DELETE /activities/{id}`: Delete activity (`204 No Content`).
- `GET /activities/summary?days=30`: Aggregated minutes by category.

### Goals
- `POST /goals`: Create goal (`title`, `description`, `target_value`, `target_type`, `start_date`, `end_date`).
- `GET /goals`: List goals.
- `PATCH /goals/{id}`: Update progress or completion status.
- `DELETE /goals/{id}`: Delete goal (`204 No Content`).
- `GET /goals/progress`: Percent progress towards active goals.

---

## 5. AI Companion Endpoints

- `GET /companion/status`: Check provider configuration status.
- `POST /companion/conversations`: Start a conversation thread.
- `GET /companion/conversations`: List user conversation threads.
- `GET /companion/conversations/{id}/messages`: Retrieve conversation message history.
- `POST /companion/conversations/{id}/messages`: Send message (`content`, `consent_to_ai_processing`, `include_wellness_context`).
- `DELETE /companion/conversations/{id}`: Delete conversation thread (`204 No Content`).
