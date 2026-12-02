from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database.dependencies import get_db
from app.models.user import User
from app.repositories.journal_repository import JournalRepository
from app.repositories.mood_repository import MoodRepository
from app.services.activity_service import ActivityService
from app.services.digital_twin_service import DigitalTwinService
from app.services.goal_service import GoalService
from app.services.habit_service import HabitService
from app.services.insight_service import InsightService
from app.services.recommendation_service import RecommendationService
from app.services.sleep_service import SleepService

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("", summary="Aggregate dashboard data for the front end")
def get_dashboard(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    current_twin = DigitalTwinService.refresh_user_twin(db, current_user.id)
    recent_mood = MoodRepository.get_user_entries(db, current_user.id, limit=10)
    recent_journal_entries = JournalRepository.get_user_entries(db, current_user.id, limit=10)
    latest_insights = InsightService.list_insights(db, current_user.id, limit=5)
    latest_recommendations = RecommendationService.list_recommendations(db, current_user.id, limit=5)
    habit_completion = {"items": HabitService.get_summary(db, current_user.id)}
    goal_progress = GoalService.get_progress(db, current_user.id)
    activity_summary = ActivityService.get_summary(db, current_user.id, days=30)

    return {
        "current_digital_twin": {
            "mood_score": current_twin.mood_score,
            "stress_score": current_twin.stress_score,
            "energy_score": current_twin.energy_score,
            "sleep_consistency": current_twin.sleep_consistency,
            "habit_consistency": current_twin.habit_consistency,
            "goal_progress": current_twin.goal_progress,
            "dominant_emotions": current_twin.dominant_emotions,
            "metadata": current_twin.twin_metadata,
        },
        "recent_mood": [{
            "id": str(m.id),
            "mood_score": m.mood_score,
            "stress_level": m.stress_level,
            "energy_level": m.energy_level,
            "note": m.note,
            "created_at": m.created_at.isoformat(),
        } for m in recent_mood],
        "mood_trend": {
            "sample_size": len(recent_mood),
            "direction": (current_twin.twin_metadata or {}).get("mood_trend", "insufficient_data"),
            "average": current_twin.mood_score,
        },
        "stress_trend": {
            "sample_size": len(recent_mood),
            "average": current_twin.stress_score,
        },
        "sleep_summary": SleepService.get_summary(db, current_user.id, days=30),
        "activity_summary": activity_summary,
        "habit_completion": habit_completion,
        "goal_progress": goal_progress,
        "recent_journal_entries": [{
            "id": str(j.id),
            "title": j.title,
            "content": j.content,
            "sentiment_analysis": j.sentiment_analysis,
            "created_at": j.created_at.isoformat(),
        } for j in recent_journal_entries],
        "latest_insights": [{
            "id": str(i.id),
            "title": i.title,
            "description": i.description,
            "category": i.category,
            "confidence": i.confidence,
            "evidence": i.evidence,
            "created_at": i.created_at.isoformat(),
        } for i in latest_insights],
        "latest_recommendations": [{
            "id": str(r.id),
            "recommendation": r.recommendation,
            "reason": r.reason,
            "priority": r.priority,
            "category": r.category,
            "evidence": r.evidence,
            "created_at": r.created_at.isoformat(),
        } for r in latest_recommendations],
    }
