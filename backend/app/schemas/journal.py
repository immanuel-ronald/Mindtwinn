from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class JournalCreate(BaseModel):
    title: str | None = Field(default=None, description="Optional title for the journal entry")
    content: str = Field(..., min_length=1, description="Content of the journal entry")
    mood_entry_id: UUID | None = Field(default=None, description="Optional associated mood entry ID")
    tags: list[str] = Field(default_factory=list, description="Tags associated with the entry")
    is_private: bool = Field(default=True, description="Privacy status of the journal entry")


class JournalUpdate(BaseModel):
    title: str | None = Field(default=None, description="Updated title")
    content: str | None = Field(default=None, min_length=1, description="Updated content")
    mood_entry_id: UUID | None = Field(default=None, description="Updated mood entry ID")
    tags: list[str] | None = Field(default=None, description="Updated tags")
    is_private: bool | None = Field(default=None, description="Updated privacy status")


class JournalResponse(BaseModel):
    id: UUID
    user_id: UUID
    title: str | None
    content: str
    mood_entry_id: UUID | None
    tags: list[str]
    is_private: bool
    sentiment_analysis: dict = Field(default_factory=dict)
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class JournalSummary(BaseModel):
    id: UUID
    title: str | None
    created_at: datetime
    is_private: bool
    tags: list[str]

    model_config = ConfigDict(from_attributes=True)
