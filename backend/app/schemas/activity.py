from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class ActivityCreate(BaseModel):
    activity_type: str = Field(..., min_length=1, max_length=80)
    category: str = Field(default="general", min_length=1, max_length=50)
    duration_minutes: int = Field(..., ge=1)
    intensity: int = Field(..., ge=1, le=10)
    occurred_at: datetime
    note: str | None = None


class ActivityUpdate(BaseModel):
    activity_type: str | None = Field(default=None, min_length=1, max_length=80)
    category: str | None = Field(default=None, min_length=1, max_length=50)
    duration_minutes: int | None = Field(default=None, ge=1)
    intensity: int | None = Field(default=None, ge=1, le=10)
    occurred_at: datetime | None = None
    note: str | None = None


class ActivityResponse(BaseModel):
    id: UUID
    user_id: UUID
    activity_type: str
    category: str = "general"
    duration_minutes: int
    intensity: int
    occurred_at: datetime
    note: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
