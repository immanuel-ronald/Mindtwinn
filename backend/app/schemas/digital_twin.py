from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class DigitalTwinResponse(BaseModel):
    id: UUID
    user_id: UUID
    mood_score: float | None
    mood_variability: float | None
    stress_score: float | None
    energy_score: float | None
    sleep_consistency: float | None
    activity_level: float | None
    journaling_frequency: float | None
    dominant_emotions: list[str]
    habit_consistency: float | None
    goal_progress: float | None
    twin_metadata: dict
    updated_at: datetime
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DigitalTwinSnapshotResponse(BaseModel):
    algorithm_version: str | None = None
    window_findings: list[dict] | None = None
    id: UUID
    digital_twin_id: UUID
    user_id: UUID
    timestamp: datetime
    mood_score: float | None
    stress_score: float | None
    energy_score: float | None
    sleep_score: float | None
    activity_score: float | None
    emotional_distribution: dict
    habit_score: float | None

    model_config = ConfigDict(from_attributes=True)


class DashboardResponse(BaseModel):
    current_digital_twin: dict
    recent_mood: list[dict]
    mood_trend: dict
    stress_trend: dict
    sleep_summary: dict
    habit_completion: dict
    goal_progress: list[dict]
    recent_journal_entries: list[dict]
    latest_insights: list[dict]
    latest_recommendations: list[dict]
