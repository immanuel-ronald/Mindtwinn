from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.sleep import SleepEntry


class SleepRepository:
    @staticmethod
    def create(db: Session, entry: SleepEntry) -> SleepEntry:
        db.add(entry)
        db.commit()
        db.refresh(entry)
        return entry

    @staticmethod
    def get_by_id(db: Session, sleep_id: UUID) -> SleepEntry | None:
        return db.query(SleepEntry).filter(SleepEntry.id == sleep_id).first()

    @staticmethod
    def get_user_entries(db: Session, user_id: UUID, skip: int = 0, limit: int = 20):
        return (
            db.query(SleepEntry)
            .filter(SleepEntry.user_id == user_id)
            .order_by(SleepEntry.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    @staticmethod
    def update(db: Session, entry: SleepEntry, update_data: dict) -> SleepEntry:
        for key, value in update_data.items():
            if value is not None:
                setattr(entry, key, value)
        db.commit()
        db.refresh(entry)
        return entry

    @staticmethod
    def delete(db: Session, entry: SleepEntry) -> None:
        db.delete(entry)
        db.commit()

    @staticmethod
    def get_summary(db: Session, user_id: UUID, days: int = 30):
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        query = (
            db.query(
                func.count(SleepEntry.id).label("total_entries"),
                func.avg(SleepEntry.sleep_duration_hours).label("avg_duration"),
                func.avg(SleepEntry.sleep_quality).label("avg_quality"),
                func.avg(SleepEntry.interruptions).label("avg_interruptions"),
            )
            .filter(SleepEntry.user_id == user_id)
            .filter(SleepEntry.created_at >= cutoff)
            .first()
        )
        return {
            "total_entries": query.total_entries or 0,
            "average_duration_hours": round(float(query.avg_duration), 2) if query.avg_duration is not None else None,
            "average_quality": round(float(query.avg_quality), 2) if query.avg_quality is not None else None,
            "average_interruptions": round(float(query.avg_interruptions), 2) if query.avg_interruptions is not None else None,
            "period_days": days,
        }
