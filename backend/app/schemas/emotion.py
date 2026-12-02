from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class EmotionCreate(BaseModel):
    label: str = Field(..., min_length=1, max_length=50)
    intensity: int = Field(default=5, ge=1, le=10)
    note: str | None = None


class EmotionResponse(BaseModel):
    id: UUID
    user_id: UUID
    label: str
    intensity: int
    note: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
