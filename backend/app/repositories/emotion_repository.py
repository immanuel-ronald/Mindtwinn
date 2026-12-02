from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.emotion import EmotionEntry


class EmotionRepository:
    @staticmethod
    def create(db: Session, entry: EmotionEntry) -> EmotionEntry:
        db.add(entry)
        db.commit()
        db.refresh(entry)
        return entry

    @staticmethod
    def get_user_entries(db: Session, user_id: UUID, skip: int = 0, limit: int = 20):
        return (
            db.query(EmotionEntry)
            .filter(EmotionEntry.user_id == user_id)
            .order_by(EmotionEntry.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    @staticmethod
    def get_by_id(db: Session, emotion_id: UUID) -> EmotionEntry | None:
        return db.query(EmotionEntry).filter(EmotionEntry.id == emotion_id).first()

    @staticmethod
    def delete(db: Session, entry: EmotionEntry) -> None:
        db.delete(entry)
        db.commit()

    @staticmethod
    def aggregate_by_label(db: Session, user_id: UUID, days: int = 30):
        cutoff = func.now()
        return (
            db.query(EmotionEntry.label, func.count(EmotionEntry.id).label("count"))
            .filter(EmotionEntry.user_id == user_id)
            .group_by(EmotionEntry.label)
            .order_by(func.count(EmotionEntry.id).desc())
            .all()
        )
