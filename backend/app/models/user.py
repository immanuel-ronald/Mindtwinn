import uuid
from datetime import datetime, timezone

from sqlalchemy import Boolean, Column, Date, DateTime, Integer, JSON, String, Text, false
from sqlalchemy.dialects.postgresql import UUID

from app.database.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    full_name = Column(String, nullable=False)
    email = Column(String, unique=True, nullable=False, index=True)
    password_hash = Column(String, nullable=False)
    token_version = Column(Integer, nullable=False, default=0, server_default="0")
    ai_memory_enabled = Column(Boolean, nullable=False, default=False, server_default=false())
    ai_memory_cleared_at = Column(DateTime(timezone=True), nullable=True)
    timezone = Column(String, nullable=True, default="UTC")
    date_of_birth = Column(Date, nullable=True)
    wellness_preferences = Column(JSON, nullable=False, default=dict)
    notification_preferences = Column(JSON, nullable=False, default=dict)
    is_active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))

    # Relationships are defined lazily via the ORM and do not require explicit declarations here.
    # Additional models will attach their own backrefs as needed.
