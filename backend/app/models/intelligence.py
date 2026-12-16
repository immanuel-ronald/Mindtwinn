from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import Column, DateTime, ForeignKey, JSON, String, Text
from sqlalchemy.dialects.postgresql import UUID

from app.database.database import Base


class WellnessKnowledgeIndex(Base):
    __tablename__ = "wellness_knowledge_indexes"

    version = Column(String(64), primary_key=True)
    passages = Column(JSON, nullable=False)


class CompanionMemoryNote(Base):
    __tablename__ = "companion_memory_notes"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))


class RevokedSession(Base):
    __tablename__ = "revoked_sessions"

    id = Column(String(36), primary_key=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=False, index=True)

class PersonalMemoryVector(Base):
    __tablename__ = "personal_memory_vectors"

    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), primary_key=True)
    source_type = Column(String(48), primary_key=True)
    source_id = Column(UUID(as_uuid=True), primary_key=True)
    digest = Column(String(64), nullable=False)
    embedding = Column(JSON, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))
