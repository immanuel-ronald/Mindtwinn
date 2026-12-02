from datetime import datetime, timedelta, timezone
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.activity import ActivityEntry


class ActivityRepository:
    @staticmethod
    def create(db: Session, entry: ActivityEntry) -> ActivityEntry:
        db.add(entry)
        db.commit()
        db.refresh(entry)
        return entry

    @staticmethod
    def get_by_id(db: Session, activity_id: UUID) -> ActivityEntry | None:
        return db.query(ActivityEntry).filter(ActivityEntry.id == activity_id).first()

    @staticmethod
    def get_user_entries(db: Session, user_id: UUID, skip: int = 0, limit: int = 20):
        return (
            db.query(ActivityEntry)
            .filter(ActivityEntry.user_id == user_id)
            .order_by(ActivityEntry.occurred_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    @staticmethod
    def update(db: Session, entry: ActivityEntry, update_data: dict) -> ActivityEntry:
        for key, value in update_data.items():
            if value is not None:
                setattr(entry, key, value)
        db.commit()
        db.refresh(entry)
        return entry

    @staticmethod
    def delete(db: Session, entry: ActivityEntry) -> None:
        db.delete(entry)
        db.commit()

    @staticmethod
    def get_summary(db: Session, user_id: UUID, days: int = 30):
        cutoff = datetime.now(timezone.utc) - timedelta(days=days)
        query = (
            db.query(
                func.count(ActivityEntry.id).label("total_entries"),
                func.avg(ActivityEntry.duration_minutes).label("avg_duration"),
                func.avg(ActivityEntry.intensity).label("avg_intensity"),
                ActivityEntry.activity_type,
                ActivityEntry.category,
                func.sum(ActivityEntry.duration_minutes).label("total_minutes"),
            )
            .filter(ActivityEntry.user_id == user_id)
            .filter(ActivityEntry.occurred_at >= cutoff)
            .group_by(ActivityEntry.activity_type, ActivityEntry.category)
            .all()
        )
        return [
            {
                "activity_type": item[3],
                "category": item[4] or "general",
                "total_entries": item[0],
                "total_minutes": int(item[5] or 0),
                "avg_duration": round(float(item[1]), 2) if item[1] is not None else None,
                "avg_intensity": round(float(item[2]), 2) if item[2] is not None else None,
            }
            for item in query
        ]
