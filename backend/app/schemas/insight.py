from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class InsightCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    description: str = Field(..., min_length=1)
    category: str = Field(default="general", max_length=50)
    confidence: float = Field(default=0.0, ge=0, le=1)
    evidence: dict = Field(default_factory=dict)


class InsightResponse(BaseModel):
    id: UUID
    user_id: UUID
    title: str
    description: str
    category: str
    confidence: float
    evidence: dict
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
