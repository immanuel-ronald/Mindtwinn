import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, Integer, Text, DateTime, ForeignKey, JSON
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.database import Base


class MoodEntry(Base):
    __tablename__ = "mood_entries"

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

    mood_score = Column(
        Integer,
        nullable=False,
        comment="Scale 1 (lowest/worst) to 10 (highest/best)"
    )

    energy_level = Column(
        Integer,
        nullable=True,
        comment="Scale 1 to 10"
    )

    stress_level = Column(
        Integer,
        nullable=True,
        comment="Scale 1 to 10"
    )

    note = Column(
        Text,
        nullable=True
    )

    tags = Column(
        JSON,
        nullable=False,
        default=list
    )

    created_at = Column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        index=True
    )

    # Relationships
    user = relationship("User", backref="mood_entries")
