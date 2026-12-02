from uuid import UUID

from sqlalchemy.orm import Session

from ai.insight_engine import InsightEngine
from app.models.activity import ActivityEntry
from app.models.habit import HabitLog
from app.models.insight import Insight
from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.sleep import SleepEntry
from app.repositories.insight_repository import InsightRepository
from app.schemas.insight import InsightCreate


class InsightService:
    @staticmethod
    def generate_for_user(db: Session, user_id: UUID) -> list[Insight]:
        moods = db.query(MoodEntry).filter(MoodEntry.user_id == user_id).order_by(MoodEntry.created_at.desc()).limit(30).all()
        sleeps = db.query(SleepEntry).filter(SleepEntry.user_id == user_id).order_by(SleepEntry.created_at.desc()).limit(30).all()
        activities = db.query(ActivityEntry).filter(ActivityEntry.user_id == user_id).order_by(ActivityEntry.occurred_at.desc()).limit(30).all()
        journals = db.query(JournalEntry).filter(JournalEntry.user_id == user_id).order_by(JournalEntry.created_at.desc()).limit(30).all()
        habit_logs = db.query(HabitLog).filter(HabitLog.user_id == user_id).order_by(HabitLog.logged_on.desc()).limit(60).all()

        generated = InsightEngine.generate(moods, sleeps, activities, journals=journals, habit_logs=habit_logs)
        existing = {(item.title, item.category) for item in InsightRepository.get_user_insights(db, user_id, limit=50)}
        created = []
        for data in generated:
            if (data["title"], data["category"]) in existing:
                continue
            created.append(Insight(user_id=user_id, **data))
        if created:
            db.add_all(created)
            db.commit()
        return created

    @staticmethod
    def create_insight(db: Session, user_id: UUID, data: InsightCreate) -> Insight:
        insight = Insight(user_id=user_id, title=data.title, description=data.description, category=data.category, confidence=data.confidence, evidence=data.evidence)
        return InsightRepository.create(db, insight)

    @staticmethod
    def list_insights(db: Session, user_id: UUID, limit: int = 10):
        return InsightRepository.get_user_insights(db, user_id, limit=limit)
