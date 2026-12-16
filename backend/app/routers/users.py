from datetime import datetime, timezone

from fastapi import APIRouter, Depends, status
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database.dependencies import get_db
from app.models.activity import ActivityEntry
from app.models.companion import CompanionConversation, CompanionMessage
from app.models.digital_twin import DigitalTwin, DigitalTwinSnapshot
from app.models.emotion import EmotionEntry
from app.models.goal import Goal, GoalProgressEntry
from app.models.habit import Habit, HabitLog
from app.models.intelligence import CompanionMemoryNote
from app.models.insight import Insight
from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.recommendation import Recommendation
from app.models.sleep import SleepEntry
from app.models.user import User
from app.schemas.user import UserPatch, UserResponse

router = APIRouter(prefix="/users", tags=["Users"])


@router.get("/me", response_model=UserResponse, summary="Get the current user profile")
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.patch("/me", response_model=UserResponse, summary="Update the current user profile")
def patch_me(data: UserPatch, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    update_data = data.model_dump(exclude_unset=True)
    for key, value in update_data.items():
        if value is not None:
            setattr(current_user, key, value)
    db.commit()
    db.refresh(current_user)
    return current_user


@router.get("/me/export", summary="Export all personal wellness records as JSON")
def export_my_data(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    uid = current_user.id
    moods = db.query(MoodEntry).filter(MoodEntry.user_id == uid).order_by(MoodEntry.created_at.desc()).all()
    emotions = db.query(EmotionEntry).filter(EmotionEntry.user_id == uid).order_by(EmotionEntry.created_at.desc()).all()
    journals = db.query(JournalEntry).filter(JournalEntry.user_id == uid).order_by(JournalEntry.created_at.desc()).all()
    sleeps = db.query(SleepEntry).filter(SleepEntry.user_id == uid).order_by(SleepEntry.created_at.desc()).all()
    activities = db.query(ActivityEntry).filter(ActivityEntry.user_id == uid).order_by(ActivityEntry.occurred_at.desc()).all()
    habits = db.query(Habit).filter(Habit.user_id == uid).order_by(Habit.created_at.desc()).all()
    habit_logs = db.query(HabitLog).filter(HabitLog.user_id == uid).order_by(HabitLog.logged_on.desc()).all()
    goals = db.query(Goal).filter(Goal.user_id == uid).order_by(Goal.created_at.desc()).all()
    twin = db.query(DigitalTwin).filter(DigitalTwin.user_id == uid).first()
    snapshots = db.query(DigitalTwinSnapshot).filter(DigitalTwinSnapshot.user_id == uid).order_by(DigitalTwinSnapshot.timestamp.desc()).all()
    insights = db.query(Insight).filter(Insight.user_id == uid).order_by(Insight.created_at.desc()).all()
    recommendations = db.query(Recommendation).filter(Recommendation.user_id == uid).order_by(Recommendation.created_at.desc()).all()
    conversations = db.query(CompanionConversation).filter(CompanionConversation.user_id == uid).order_by(CompanionConversation.updated_at.desc()).all()
    messages = db.query(CompanionMessage).filter(CompanionMessage.user_id == uid).order_by(CompanionMessage.created_at.asc()).all()

    return {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "user": {
            "id": str(current_user.id),
            "full_name": current_user.full_name,
            "email": current_user.email,
            "timezone": current_user.timezone,
            "date_of_birth": current_user.date_of_birth.isoformat() if current_user.date_of_birth else None,
            "wellness_preferences": current_user.wellness_preferences,
            "notification_preferences": current_user.notification_preferences,
            "created_at": current_user.created_at.isoformat() if current_user.created_at else None,
        },
        "mood_entries": [
            {
                "id": str(m.id), "mood_score": m.mood_score, "energy_level": m.energy_level,
                "stress_level": m.stress_level, "note": m.note, "tags": m.tags,
                "created_at": m.created_at.isoformat(),
            }
            for m in moods
        ],
        "emotion_entries": [
            {"id": str(e.id), "label": e.label, "intensity": e.intensity, "note": e.note, "created_at": e.created_at.isoformat()}
            for e in emotions
        ],
        "journal_entries": [
            {
                "id": str(j.id), "title": j.title, "content": j.content, "tags": j.tags,
                "is_private": j.is_private, "sentiment_analysis": j.sentiment_analysis,
                "created_at": j.created_at.isoformat(), "updated_at": j.updated_at.isoformat(),
            }
            for j in journals
        ],
        "sleep_entries": [
            {
                "id": str(s.id), "sleep_duration_hours": s.sleep_duration_hours, "sleep_quality": s.sleep_quality,
                "bedtime": s.bedtime.isoformat(), "wake_time": s.wake_time.isoformat(),
                "interruptions": s.interruptions, "note": s.note, "created_at": s.created_at.isoformat(),
            }
            for s in sleeps
        ],
        "activity_entries": [
            {
                "id": str(a.id), "activity_type": a.activity_type, "category": getattr(a, "category", "general"),
                "duration_minutes": a.duration_minutes, "intensity": a.intensity,
                "occurred_at": a.occurred_at.isoformat(), "note": a.note,
            }
            for a in activities
        ],
        "habits": [
            {
                "id": str(h.id), "name": h.name, "description": h.description,
                "target_frequency": h.target_frequency, "target_count": h.target_count, "is_active": h.is_active,
            }
            for h in habits
        ],
        "habit_logs": [
            {"id": str(l.id), "habit_id": str(l.habit_id), "completed": l.completed, "logged_on": l.logged_on.isoformat()}
            for l in habit_logs
        ],
        "goals": [
            {
                "id": str(g.id), "title": g.title, "description": g.description,
                "target_value": g.target_value, "current_value": g.current_value, "target_type": g.target_type,
                "start_date": g.start_date.isoformat() if g.start_date else None,
                "end_date": g.end_date.isoformat() if g.end_date else None,
                "is_completed": g.is_completed,
            }
            for g in goals
        ],
        "digital_twin": {
            "mood_score": twin.mood_score,
            "stress_score": twin.stress_score,
            "energy_score": twin.energy_score,
            "sleep_consistency": twin.sleep_consistency,
            "activity_level": twin.activity_level,
            "habit_consistency": twin.habit_consistency,
            "goal_progress": twin.goal_progress,
            "dominant_emotions": twin.dominant_emotions,
            "metadata": twin.twin_metadata,
        } if twin else None,
        "digital_twin_snapshots": [
            {"timestamp": s.timestamp.isoformat(), "mood_score": s.mood_score, "stress_score": s.stress_score, "energy_score": s.energy_score}
            for s in snapshots
        ],
        "insights": [{"title": i.title, "description": i.description, "category": i.category, "confidence": i.confidence} for i in insights],
        "recommendations": [{"recommendation": r.recommendation, "reason": r.reason, "category": r.category, "priority": r.priority} for r in recommendations],
        "goal_progress_history": [
            {"goal_id": str(entry.goal_id), "current_value": entry.current_value, "target_value": entry.target_value,
             "is_completed": entry.is_completed, "recorded_at": entry.recorded_at.isoformat()}
            for entry in db.query(GoalProgressEntry).join(Goal).filter(Goal.user_id == uid).all()
        ],
        "companion_memory_notes": [
            {"id": str(note.id), "content": note.content, "created_at": note.created_at.isoformat()}
            for note in db.query(CompanionMemoryNote).filter_by(user_id=uid).all()
        ],
        "companion_conversations": [
            {"id": str(c.id), "title": c.title, "created_at": c.created_at.isoformat()}
            for c in conversations
        ],
        "companion_messages": [
            {"conversation_id": str(m.conversation_id), "role": m.role, "content": m.content, "context_shared": m.context_shared, "created_at": m.created_at.isoformat()}
            for m in messages
        ],
    }


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT, summary="Delete the current user account")
def delete_me(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    # Let the database cascade deletion instead of nulling required relationship keys.
    db.execute(delete(User).where(User.id == current_user.id))
    db.commit()
    return None
