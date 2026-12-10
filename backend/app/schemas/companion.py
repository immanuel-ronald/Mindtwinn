from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator


class CompanionConversationCreate(BaseModel):
    title: str | None = Field(default=None, max_length=160)

    @field_validator("title")
    @classmethod
    def normalize_title(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        return value or None


class CompanionConversationResponse(BaseModel):
    id: UUID
    user_id: UUID
    title: str
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CompanionMessageCreate(BaseModel):
    content: str = Field(min_length=1, max_length=4000)
    consent_to_ai_processing: bool
    include_wellness_context: bool = False
    include_memory: bool = False

    @field_validator("content")
    @classmethod
    def normalize_content(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Message cannot be empty")
        return value


class CompanionMemorySettings(BaseModel):
    enabled: bool


class CompanionMessageResponse(BaseModel):
    id: UUID
    conversation_id: UUID
    user_id: UUID
    role: str
    content: str
    context_shared: bool
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class CompanionSendResponse(BaseModel):
    user_message: CompanionMessageResponse
    assistant_message: CompanionMessageResponse