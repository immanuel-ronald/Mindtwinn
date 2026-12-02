from uuid import UUID

from sqlalchemy.orm import Session

from ai.recommendation_engine import RecommendationEngine
from ai.trends import BehaviorTrendAnalyzer
from app.models.activity import ActivityEntry
from app.models.digital_twin import DigitalTwin
from app.models.goal import Goal
from app.models.habit import Habit, HabitLog
from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.recommendation import Recommendation
from app.repositories.recommendation_repository import RecommendationRepository
from app.repositories.sleep_repository import SleepRepository
from app.schemas.recommendation import RecommendationCreate


class RecommendationService:
    @staticmethod
    def generate_for_user(db: Session, user_id: UUID) -> list[Recommendation]:
        twin = db.query(DigitalTwin).filter(DigitalTwin.user_id == user_id).first()
        if twin is None:
            return []

        logs = db.query(HabitLog).filter(HabitLog.user_id == user_id).limit(30).all()
        completion = sum(1 for log in logs if log.completed) / max(len(logs), 1)
        sleep_summary = SleepRepository.get_summary(db, user_id, days=30)
        moods = db.query(MoodEntry).filter(MoodEntry.user_id == user_id).order_by(MoodEntry.created_at.desc()).limit(30).all()
        mood_trend = BehaviorTrendAnalyzer.calculate_mood_trends([
            {"mood_score": m.mood_score, "created_at": m.created_at.isoformat()}
            for m in moods
        ])

        context = {
            "mood_count": len(moods),
            "sleep_count": sleep_summary.get("total_entries", 0),
            "activity_count": db.query(ActivityEntry).filter(ActivityEntry.user_id == user_id).count(),
            "habit_count": db.query(Habit).filter(Habit.user_id == user_id, Habit.is_active.is_(True)).count(),
            "goal_count": db.query(Goal).filter(Goal.user_id == user_id).count(),
            "journal_count": db.query(JournalEntry).filter(JournalEntry.user_id == user_id).count(),
            "mood_trend": mood_trend.get("trend_direction"),
        }

        generated = RecommendationEngine.generate(twin, sleep_summary, completion, context=context)
        existing = {(item.recommendation, item.category) for item in RecommendationRepository.get_user_recommendations(db, user_id, limit=50)}
        created = []
        for data in generated:
            if (data["recommendation"], data["category"]) in existing:
                continue
            created.append(Recommendation(user_id=user_id, **data))
        if created:
            db.add_all(created)
            db.commit()
        return created

    @staticmethod
    def create_recommendation(db: Session, user_id: UUID, data: RecommendationCreate) -> Recommendation:
        recommendation = Recommendation(
            user_id=user_id,
            recommendation=data.recommendation,
            reason=data.reason,
            priority=data.priority,
            category=data.category,
            evidence=data.evidence,
        )
        return RecommendationRepository.create(db, recommendation)

    @staticmethod
    def list_recommendations(db: Session, user_id: UUID, limit: int = 10):
        return RecommendationRepository.get_user_recommendations(db, user_id, limit=limit)
