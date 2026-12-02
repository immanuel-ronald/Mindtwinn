from datetime import datetime, timedelta, timezone
from uuid import UUID
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.mood import MoodEntry


class MoodRepository:

    @staticmethod
    def create(db: Session, entry: MoodEntry) -> MoodEntry:
        db.add(entry)
        db.commit()
        db.refresh(entry)
        return entry

    @staticmethod
    def get_by_id(db: Session, mood_id: UUID) -> MoodEntry | None:
        return db.query(MoodEntry).filter(MoodEntry.id == mood_id).first()

    @staticmethod
    def get_user_entries(
        db: Session,
        user_id: UUID,
        skip: int = 0,
        limit: int = 20
    ) -> list[MoodEntry]:
        return (
            db.query(MoodEntry)
            .filter(MoodEntry.user_id == user_id)
            .order_by(MoodEntry.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    @staticmethod
    def update(
        db: Session,
        db_entry: MoodEntry,
        update_data: dict
    ) -> MoodEntry:
        for key, value in update_data.items():
            if value is not None:
                setattr(db_entry, key, value)
        db.commit()
        db.refresh(db_entry)
        return db_entry

    @staticmethod
    def delete(db: Session, db_entry: MoodEntry) -> None:
        db.delete(db_entry)
        db.commit()

    @staticmethod
    def get_user_stats(
        db: Session,
        user_id: UUID,
        days: int = 30
    ) -> dict:
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        query = (
            db.query(
                func.count(MoodEntry.id).label("total_entries"),
                func.avg(MoodEntry.mood_score).label("avg_mood"),
                func.avg(MoodEntry.energy_level).label("avg_energy"),
                func.avg(MoodEntry.stress_level).label("avg_stress")
            )
            .filter(MoodEntry.user_id == user_id)
            .filter(MoodEntry.created_at >= cutoff)
            .first()
        )

        return {
            "total_entries": query.total_entries or 0,
            "avg_mood_score": float(round(query.avg_mood, 2)) if query.avg_mood is not None else None,
            "avg_energy_level": float(round(query.avg_energy, 2)) if query.avg_energy is not None else None,
            "avg_stress_level": float(round(query.avg_stress, 2)) if query.avg_stress is not None else None,
            "period_days": days
        }
