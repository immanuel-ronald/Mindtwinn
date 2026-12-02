from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class RecommendationCreate(BaseModel):
    recommendation: str = Field(..., min_length=1)
    reason: str = Field(..., min_length=1)
    priority: int = Field(default=1, ge=1, le=5)
    category: str = Field(default="wellness", max_length=50)
    evidence: str | None = None


class RecommendationResponse(BaseModel):
    id: UUID
    user_id: UUID
    recommendation: str
    reason: str
    priority: int
    category: str
    evidence: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
