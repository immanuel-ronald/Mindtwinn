from app.services.twin_windows import wellness_windows
from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func
from sqlalchemy.orm import Session

from ai.digital_twin import DigitalTwinSynthesizer
from app.models.activity import ActivityEntry
from app.models.digital_twin import DigitalTwin, DigitalTwinSnapshot
from app.models.emotion import EmotionEntry
from app.models.goal import Goal
from app.models.habit import Habit, HabitLog
from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.sleep import SleepEntry
from app.models.user import User
from app.repositories.digital_twin_repository import DigitalTwinRepository


def _serialize_mood(m: MoodEntry) -> dict:
    return {
        "id": str(m.id),
        "mood_score": m.mood_score,
        "energy_level": m.energy_level,
        "stress_level": m.stress_level,
        "note": m.note,
        "tags": m.tags or [],
        "created_at": m.created_at.isoformat() if m.created_at else None,
    }


def _serialize_journal(j: JournalEntry) -> dict:
    return {
        "id": str(j.id),
        "title": j.title,
        "content": j.content,
        "tags": j.tags or [],
        "sentiment_analysis": j.sentiment_analysis or {},
        "created_at": j.created_at.isoformat() if j.created_at else None,
        "updated_at": j.updated_at.isoformat() if j.updated_at else None,
    }


def _serialize_emotion(e: EmotionEntry) -> dict:
    return {
        "id": str(e.id),
        "label": e.label,
        "intensity": e.intensity,
        "created_at": e.created_at.isoformat() if e.created_at else None,
    }


def _serialize_sleep(s: SleepEntry) -> dict:
    return {
        "id": str(s.id),
        "sleep_duration_hours": s.sleep_duration_hours,
        "sleep_quality": s.sleep_quality,
        "bedtime": s.bedtime.isoformat() if s.bedtime else None,
        "wake_time": s.wake_time.isoformat() if s.wake_time else None,
        "interruptions": s.interruptions,
        "created_at": s.created_at.isoformat() if s.created_at else None,
    }


def _serialize_activity(a: ActivityEntry) -> dict:
    return {
        "id": str(a.id),
        "activity_type": a.activity_type,
        "category": getattr(a, "category", "general") or "general",
        "duration_minutes": a.duration_minutes,
        "intensity": a.intensity,
        "occurred_at": a.occurred_at.isoformat() if a.occurred_at else None,
        "created_at": a.created_at.isoformat() if a.created_at else None,
    }


def _serialize_habit(h: Habit) -> dict:
    return {
        "id": str(h.id),
        "name": h.name,
        "target_frequency": h.target_frequency,
        "target_count": h.target_count,
        "is_active": h.is_active,
    }


def _serialize_habit_log(log: HabitLog) -> dict:
    return {
        "id": str(log.id),
        "habit_id": str(log.habit_id),
        "completed": log.completed,
        "logged_on": log.logged_on.isoformat() if log.logged_on else None,
        "created_at": log.created_at.isoformat() if log.created_at else None,
    }


def _serialize_goal(g: Goal) -> dict:
    return {
        "id": str(g.id),
        "title": g.title,
        "target_value": g.target_value,
        "current_value": g.current_value,
        "target_type": g.target_type,
        "is_completed": g.is_completed,
        "updated_at": g.updated_at.isoformat() if g.updated_at else None,
    }


class DigitalTwinService:
    @staticmethod
    def get_or_create(db: Session, user_id: UUID) -> DigitalTwin:
        return DigitalTwinRepository.get_or_create(db, user_id)

    @staticmethod
    def _compute_source_fingerprint(db: Session, user_id: UUID) -> str:
        """Lightweight DB aggregate fingerprint to avoid recalculating unchanged twins on page loads."""
        parts = []
        for model, ts_col in (
            (MoodEntry, MoodEntry.created_at),
            (JournalEntry, JournalEntry.updated_at),
            (EmotionEntry, EmotionEntry.created_at),
            (SleepEntry, SleepEntry.created_at),
            (ActivityEntry, ActivityEntry.created_at),
            (Habit, Habit.updated_at),
            (HabitLog, HabitLog.created_at),
            (Goal, Goal.updated_at),
        ):
            row = db.query(func.count(model.id), func.max(ts_col)).filter(model.user_id == user_id).first()
            cnt = int(row[0] or 0)
            latest = row[1].isoformat() if row[1] else ""
            parts.append(f"{model.__tablename__}:{cnt}:{latest}")
        return "|".join(parts)

    @staticmethod
    def _load_source_records(db: Session, user_id: UUID):
        moods = db.query(MoodEntry).filter(MoodEntry.user_id == user_id).order_by(MoodEntry.created_at.desc()).limit(120).all()
        journals = db.query(JournalEntry).filter(JournalEntry.user_id == user_id).order_by(JournalEntry.created_at.desc()).limit(120).all()
        emotions = db.query(EmotionEntry).filter(EmotionEntry.user_id == user_id).order_by(EmotionEntry.created_at.desc()).limit(120).all()
        sleeps = db.query(SleepEntry).filter(SleepEntry.user_id == user_id).order_by(SleepEntry.created_at.desc()).limit(120).all()
        activities = db.query(ActivityEntry).filter(ActivityEntry.user_id == user_id).order_by(ActivityEntry.occurred_at.desc()).limit(120).all()
        habits = db.query(Habit).filter(Habit.user_id == user_id).all()
        habit_logs = db.query(HabitLog).filter(HabitLog.user_id == user_id).order_by(HabitLog.logged_on.desc()).limit(240).all()
        goals = db.query(Goal).filter(Goal.user_id == user_id).all()
        snapshots = DigitalTwinRepository.get_snapshots(db, user_id, limit=20)
        return moods, journals, emotions, sleeps, activities, habits, habit_logs, goals, snapshots

    @staticmethod
    def build_full_profile(db: Session, user: User, refresh_first: bool = True) -> dict:
        if refresh_first:
            DigitalTwinService.refresh_user_twin(db, user.id)
        moods, journals, emotions, sleeps, activities, habits, habit_logs, goals, snapshots = DigitalTwinService._load_source_records(db, user.id)
        snapshot_dicts = [
            {
                "id": str(s.id),
                "timestamp": s.timestamp.isoformat() if s.timestamp else None,
                "mood_score": s.mood_score,
                "stress_score": s.stress_score,
                "energy_score": s.energy_score,
                "sleep_score": s.sleep_score,
                "activity_score": s.activity_score,
                "habit_score": s.habit_score,
                "emotional_distribution": s.emotional_distribution or {},
            }
            for s in snapshots
        ]
        profile = DigitalTwinSynthesizer.generate_profile(
            user_name=user.full_name,
            mood_entries=[_serialize_mood(m) for m in moods],
            journal_entries=[_serialize_journal(j) for j in journals],
            emotion_entries=[_serialize_emotion(e) for e in emotions],
            sleep_entries=[_serialize_sleep(s) for s in sleeps],
            activity_entries=[_serialize_activity(a) for a in activities],
            habits=[_serialize_habit(h) for h in habits],
            habit_logs=[_serialize_habit_log(log) for log in habit_logs],
            goals=[_serialize_goal(g) for g in goals],
            snapshots=snapshot_dicts,
        )
        profile["snapshots"] = snapshot_dicts
        profile["analytics_windows"] = wellness_windows(db, user.id)
        return profile

    @staticmethod
    def refresh_user_twin(db: Session, user_id: UUID, force: bool = False) -> DigitalTwin:
        twin = DigitalTwinRepository.get_or_create(db, user_id)
        current_metadata = twin.twin_metadata or {}
        fingerprint = "windows-1|" + datetime.now(timezone.utc).date().isoformat() + "|" + DigitalTwinService._compute_source_fingerprint(db, user_id)
        if not force and current_metadata.get("source_fingerprint") == fingerprint:
            return twin

        user = db.query(User).filter(User.id == user_id).first()
        user_name = user.full_name if user else "User"
        moods, journals, emotions, sleeps, activities, habits, habit_logs, goals, snapshots = DigitalTwinService._load_source_records(db, user_id)

        profile = DigitalTwinSynthesizer.generate_profile(
            user_name=user_name,
            mood_entries=[_serialize_mood(m) for m in moods],
            journal_entries=[_serialize_journal(j) for j in journals],
            emotion_entries=[_serialize_emotion(e) for e in emotions],
            sleep_entries=[_serialize_sleep(s) for s in sleeps],
            activity_entries=[_serialize_activity(a) for a in activities],
            habits=[_serialize_habit(h) for h in habits],
            habit_logs=[_serialize_habit_log(log) for log in habit_logs],
            goals=[_serialize_goal(g) for g in goals],
            snapshots=[
                {
                    "id": str(s.id),
                    "timestamp": s.timestamp.isoformat() if s.timestamp else None,
                    "mood_score": s.mood_score,
                    "stress_score": s.stress_score,
                    "energy_score": s.energy_score,
                }
                for s in snapshots
            ],
        )

        measured = profile["measured"]
        calculated = profile["calculated"]
        mood_analysis = calculated["mood_analysis"]

        twin_metadata = {
            "source_fingerprint": fingerprint,
            "journaling_entries": len(journals),
            "mood_entries": len(moods),
            "sleep_entries": len(sleeps),
            "activity_entries": len(activities),
            "emotion_entries": len(emotions),
            "habit_logs": len(habit_logs),
            "goals": len(goals),
            "data_coverage": profile["data_coverage"],
            "mood_trend": profile["mood_trend"],
            "overall_sentiment_score": profile["overall_sentiment_score"],
            "state_summary": profile["state_summary"],
            "updated_at": datetime.now(timezone.utc).isoformat(),
        }

        twin_values = {
            "mood_score": measured["average_mood"],
            "mood_variability": mood_analysis.get("mood_volatility"),
            "stress_score": measured["average_stress"],
            "energy_score": measured["average_energy"],
            "sleep_consistency": calculated["sleep_consistency"],
            "activity_level": calculated["activity_load"],
            "journaling_frequency": float(len(journals)),
            "dominant_emotions": profile["primary_emotions_detected"],
            "habit_consistency": calculated["habit_consistency"],
            "goal_progress": calculated["goal_progress"],
        }

        updated_twin = DigitalTwinRepository.update(db, twin, {**twin_values, "twin_metadata": twin_metadata})

        has_any_signal = profile["data_coverage"]["total_records"] > 0
        if has_any_signal:
            snapshot = DigitalTwinSnapshot(
                digital_twin_id=updated_twin.id,
                algorithm_version="windows-1",
                window_findings=wellness_windows(db, user_id),
                user_id=user_id,
                mood_score=updated_twin.mood_score,
                stress_score=updated_twin.stress_score,
                energy_score=updated_twin.energy_score,
                sleep_score=updated_twin.sleep_consistency,
                activity_score=updated_twin.activity_level,
                emotional_distribution={"dominant": updated_twin.dominant_emotions[:3]},
                habit_score=updated_twin.habit_consistency,
            )
            DigitalTwinRepository.create_snapshot(db, snapshot)
            from app.services.insight_service import InsightService
            from app.services.recommendation_service import RecommendationService
            InsightService.generate_for_user(db, user_id)
            RecommendationService.generate_for_user(db, user_id)

        return updated_twin

    @staticmethod
    def get_by_user(db: Session, user_id: UUID):
        return DigitalTwinRepository.get_by_user(db, user_id)

    @staticmethod
    def get_snapshots(db: Session, user_id: UUID, limit: int = 20):
        return DigitalTwinRepository.get_snapshots(db, user_id, limit=limit)
