from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class SleepCreate(BaseModel):
    sleep_duration_hours: float = Field(..., gt=0, le=24)
    sleep_quality: int = Field(..., ge=1, le=10)
    bedtime: datetime
    wake_time: datetime
    interruptions: int | None = Field(default=0, ge=0)
    note: str | None = None


class SleepUpdate(BaseModel):
    sleep_duration_hours: float | None = Field(default=None, gt=0, le=24)
    sleep_quality: int | None = Field(default=None, ge=1, le=10)
    bedtime: datetime | None = None
    wake_time: datetime | None = None
    interruptions: int | None = Field(default=None, ge=0)
    note: str | None = None


class SleepResponse(BaseModel):
    id: UUID
    user_id: UUID
    sleep_duration_hours: float
    sleep_quality: int
    bedtime: datetime
    wake_time: datetime
    interruptions: int | None
    note: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class SleepSummary(BaseModel):
    total_entries: int
    average_duration_hours: float | None
    average_quality: float | None
    average_interruptions: float | None
    period_days: int
