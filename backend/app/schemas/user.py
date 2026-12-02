from datetime import date
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field


class UserCreate(BaseModel):
    full_name: str = Field(..., min_length=1, max_length=120)
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(..., min_length=1)
    new_password: str = Field(..., min_length=8, max_length=128)


class UserPatch(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=120)
    timezone: str | None = None
    date_of_birth: date | None = None
    wellness_preferences: dict | None = None
    notification_preferences: dict | None = None


class UserResponse(BaseModel):
    id: UUID
    full_name: str
    email: EmailStr
    timezone: str | None = None
    date_of_birth: date | None = None
    wellness_preferences: dict = Field(default_factory=dict)
    notification_preferences: dict = Field(default_factory=dict)

    model_config = ConfigDict(from_attributes=True)


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    refresh_token: str | None = None
