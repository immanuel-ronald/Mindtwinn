from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.digital_twin import DigitalTwin, DigitalTwinSnapshot


class DigitalTwinRepository:
    @staticmethod
    def get_or_create(db: Session, user_id: UUID) -> DigitalTwin:
        existing = db.query(DigitalTwin).filter(DigitalTwin.user_id == user_id).first()
        if existing:
            return existing
        twin = DigitalTwin(user_id=user_id, dominant_emotions=[], metadata={})
        db.add(twin)
        db.commit()
        db.refresh(twin)
        return twin

    @staticmethod
    def update(db: Session, twin: DigitalTwin, update_data: dict) -> DigitalTwin:
        for key, value in update_data.items():
            setattr(twin, key, value)
        twin.updated_at = datetime.now(timezone.utc)
        db.commit()
        db.refresh(twin)
        return twin

    @staticmethod
    def create_snapshot(db: Session, snapshot: DigitalTwinSnapshot) -> DigitalTwinSnapshot:
        db.add(snapshot)
        db.commit()
        db.refresh(snapshot)
        return snapshot

    @staticmethod
    def get_snapshots(db: Session, user_id: UUID, limit: int = 20):
        return (
            db.query(DigitalTwinSnapshot)
            .filter(DigitalTwinSnapshot.user_id == user_id, DigitalTwinSnapshot.invalidated_at.is_(None))
            .order_by(DigitalTwinSnapshot.timestamp.desc())
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_by_user(db: Session, user_id: UUID) -> DigitalTwin | None:
        return db.query(DigitalTwin).filter(DigitalTwin.user_id == user_id).first()
