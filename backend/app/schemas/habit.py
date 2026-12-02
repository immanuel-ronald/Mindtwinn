from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class HabitCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=100)
    description: str | None = None
    target_frequency: str = Field(default="weekly", max_length=50)
    target_count: int = Field(default=1, ge=1)


class HabitUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    description: str | None = None
    target_frequency: str | None = Field(default=None, max_length=50)
    target_count: int | None = Field(default=None, ge=1)
    is_active: bool | None = None


class HabitResponse(BaseModel):
    id: UUID
    user_id: UUID
    name: str
    description: str | None
    target_frequency: str
    target_count: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class HabitLogCreate(BaseModel):
    completed: bool = True
    logged_on: date | None = None
    note: str | None = None


class HabitLogResponse(BaseModel):
    id: UUID
    user_id: UUID
    habit_id: UUID
    completed: bool
    logged_on: date
    note: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class HabitSummary(BaseModel):
    habit_id: UUID
    name: str
    completion_rate: float
    streak: int
    weekly_performance: float
    monthly_performance: float
