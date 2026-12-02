from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict, Field


class MoodCreate(BaseModel):
    mood_score: int = Field(..., ge=1, le=10, description="Mood score on a scale from 1 (lowest) to 10 (highest)")
    energy_level: int | None = Field(default=None, ge=1, le=10, description="Energy level 1 to 10")
    stress_level: int | None = Field(default=None, ge=1, le=10, description="Stress level 1 to 10")
    note: str | None = Field(default=None, description="Optional brief text note")
    tags: list[str] = Field(default_factory=list, description="Tags associated with this check-in")


class MoodUpdate(BaseModel):
    mood_score: int | None = Field(default=None, ge=1, le=10)
    energy_level: int | None = Field(default=None, ge=1, le=10)
    stress_level: int | None = Field(default=None, ge=1, le=10)
    note: str | None = Field(default=None)
    tags: list[str] | None = Field(default=None)


class MoodResponse(BaseModel):
    id: UUID
    user_id: UUID
    mood_score: int
    energy_level: int | None
    stress_level: int | None
    note: str | None
    tags: list[str]
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class MoodStats(BaseModel):
    total_entries: int
    avg_mood_score: float | None
    avg_energy_level: float | None
    avg_stress_level: float | None
    period_days: int
