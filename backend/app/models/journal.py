import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, String, Text, Boolean, DateTime, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.database import Base


class JournalEntry(Base):
    __tablename__ = "journal_entries"

    id = Column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4
    )

    user_id = Column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    title = Column(
        String,
        nullable=True
    )

    content = Column(
        Text,
        nullable=False
    )

    mood_entry_id = Column(
        UUID(as_uuid=True),
        ForeignKey("mood_entries.id", ondelete="SET NULL"),
        nullable=True
    )

    tags = Column(
        JSON,
        nullable=False,
        default=list
    )

    sentiment_analysis = Column(JSON, nullable=False, default=dict)

    is_private = Column(
        Boolean,
        nullable=False,
        default=True
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc)
    )

    updated_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        onupdate=lambda: datetime.now(timezone.utc)
    )

    # Relationships
    user = relationship("User", backref="journal_entries")
    mood_entry = relationship("MoodEntry", backref="journal_entries")
