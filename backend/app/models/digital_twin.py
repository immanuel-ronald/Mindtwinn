import uuid
from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Float, ForeignKey, JSON, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.database import Base


class DigitalTwin(Base):
    __tablename__ = "digital_twins"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    mood_score = Column(Float, nullable=True)
    mood_variability = Column(Float, nullable=True)
    stress_score = Column(Float, nullable=True)
    energy_score = Column(Float, nullable=True)
    sleep_consistency = Column(Float, nullable=True)
    activity_level = Column(Float, nullable=True)
    journaling_frequency = Column(Float, nullable=True)
    dominant_emotions = Column(JSON, nullable=False, default=list)
    habit_consistency = Column(Float, nullable=True)
    goal_progress = Column(Float, nullable=True)
    twin_metadata = Column("metadata", JSON, nullable=False, default=dict)
    updated_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), onupdate=lambda: datetime.now(timezone.utc))
    created_at = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc))

    user = relationship("User", backref="digital_twin")
    snapshots = relationship("DigitalTwinSnapshot", back_populates="digital_twin", cascade="all, delete-orphan")


class DigitalTwinSnapshot(Base):
    __tablename__ = "digital_twin_snapshots"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    digital_twin_id = Column(UUID(as_uuid=True), ForeignKey("digital_twins.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    timestamp = Column(DateTime(timezone=True), nullable=False, default=lambda: datetime.now(timezone.utc), index=True)
    algorithm_version = Column(String(32), nullable=True)
    window_findings = Column(JSON, nullable=True)
    invalidated_at = Column(DateTime(timezone=True), nullable=True)
    mood_score = Column(Float, nullable=True)
    stress_score = Column(Float, nullable=True)
    energy_score = Column(Float, nullable=True)
    sleep_score = Column(Float, nullable=True)
    activity_score = Column(Float, nullable=True)
    emotional_distribution = Column(JSON, nullable=False, default=dict)
    habit_score = Column(Float, nullable=True)

    user = relationship("User", backref="digital_twin_snapshots")
    digital_twin = relationship("DigitalTwin", back_populates="snapshots")
