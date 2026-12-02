from datetime import date, datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class GoalCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=150)
    description: str | None = None
    target_value: str = Field(..., min_length=1, max_length=200)
    current_value: float = Field(default=0.0, ge=0)
    target_type: str = Field(default="weekly", max_length=50)
    start_date: date | None = None
    end_date: date | None = None


class GoalUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=150)
    description: str | None = None
    target_value: str | None = Field(default=None, min_length=1, max_length=200)
    current_value: float | None = Field(default=None, ge=0)
    target_type: str | None = Field(default=None, max_length=50)
    start_date: date | None = None
    end_date: date | None = None
    is_completed: bool | None = None


class GoalResponse(BaseModel):
    id: UUID
    user_id: UUID
    title: str
    description: str | None
    target_value: str
    current_value: float
    target_type: str
    start_date: date | None = None
    end_date: date | None = None
    is_completed: bool
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class GoalProgress(BaseModel):
    goal_id: UUID
    title: str
    progress: float
    is_completed: bool
