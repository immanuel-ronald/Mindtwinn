from datetime import date, datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel
from sqlalchemy import Integer, func
from sqlalchemy.orm import Session

from ai.trends import BehaviorTrendAnalyzer
from app.auth.dependencies import get_current_user
from app.database.dependencies import get_db
from app.models.activity import ActivityEntry
from app.models.habit import HabitLog
from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.sleep import SleepEntry
from app.models.user import User
from app.services.wellbeing_report import build_report, interpret_report
from app.services.digital_twin_service import DigitalTwinService

router = APIRouter(
    prefix="/analytics",
    tags=["Digital Twin Analytics"]
)


@router.get(
    "/digital-twin",
    status_code=status.HTTP_200_OK,
    summary="Get user Digital Twin behavioral synthesis profile"
)
def get_digital_twin_profile(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return DigitalTwinService.build_full_profile(db, current_user, refresh_first=True)


@router.get(
    "/trends",
    status_code=status.HTTP_200_OK,
    summary="Get daily wellness time-series and cross-dimension correlations"
)
def get_wellness_trends(
    days: int = Query(30, ge=7, le=180),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    moods = db.query(MoodEntry).filter(MoodEntry.user_id == current_user.id, MoodEntry.created_at >= cutoff).all()
    sleeps = db.query(SleepEntry).filter(SleepEntry.user_id == current_user.id, SleepEntry.created_at >= cutoff).all()
    activities = db.query(ActivityEntry).filter(ActivityEntry.user_id == current_user.id, ActivityEntry.occurred_at >= cutoff).all()
    journals = db.query(JournalEntry).filter(JournalEntry.user_id == current_user.id, JournalEntry.created_at >= cutoff).all()
    habit_logs = db.query(HabitLog).filter(HabitLog.user_id == current_user.id, HabitLog.created_at >= cutoff).all()

    daily_series = BehaviorTrendAnalyzer.build_daily_series(
        moods=[{"mood_score": m.mood_score, "energy_level": m.energy_level, "stress_level": m.stress_level, "created_at": m.created_at.isoformat()} for m in moods],
        sleeps=[{"sleep_duration_hours": s.sleep_duration_hours, "sleep_quality": s.sleep_quality, "wake_time": s.wake_time.isoformat() if s.wake_time else None, "created_at": s.created_at.isoformat()} for s in sleeps],
        activities=[{"duration_minutes": a.duration_minutes, "intensity": a.intensity, "occurred_at": a.occurred_at.isoformat()} for a in activities],
        journals=[{"sentiment_analysis": j.sentiment_analysis, "created_at": j.created_at.isoformat()} for j in journals],
        habit_logs=[{"completed": l.completed, "logged_on": l.logged_on.isoformat()} for l in habit_logs],
        days=days,
    )
    relationships = BehaviorTrendAnalyzer.compute_cross_dimension_correlations(daily_series)
    return {
        "period_days": days,
        "daily_series": daily_series,
        "relationships": relationships,
    }


def _summary(db: Session, user_id, days: int) -> dict:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    mood = db.query(
        func.count(MoodEntry.id).label("entries"),
        func.avg(MoodEntry.mood_score).label("average_mood"),
        func.avg(MoodEntry.stress_level).label("average_stress"),
        func.avg(MoodEntry.energy_level).label("average_energy"),
    ).filter(MoodEntry.user_id == user_id, MoodEntry.created_at >= cutoff).first()
    sleep = db.query(
        func.count(SleepEntry.id).label("entries"),
        func.avg(SleepEntry.sleep_duration_hours).label("average_duration"),
        func.avg(SleepEntry.sleep_quality).label("average_quality"),
    ).filter(SleepEntry.user_id == user_id, SleepEntry.created_at >= cutoff).first()
    activity = db.query(
        func.count(ActivityEntry.id).label("entries"),
        func.sum(ActivityEntry.duration_minutes).label("minutes"),
    ).filter(ActivityEntry.user_id == user_id, ActivityEntry.occurred_at >= cutoff).first()
    habits = db.query(
        func.count(HabitLog.id).label("entries"),
        func.sum(func.cast(HabitLog.completed, Integer)).label("completed"),
    ).filter(HabitLog.user_id == user_id, HabitLog.created_at >= cutoff).first()
    habit_entries = int(habits.entries or 0)
    return {
        "period_days": days,
        "mood": {"entries": int(mood.entries or 0), "average": round(float(mood.average_mood), 2) if mood.average_mood is not None else None, "stress": round(float(mood.average_stress), 2) if mood.average_stress is not None else None, "energy": round(float(mood.average_energy), 2) if mood.average_energy is not None else None},
        "sleep": {"entries": int(sleep.entries or 0), "average_duration_hours": round(float(sleep.average_duration), 2) if sleep.average_duration is not None else None, "average_quality": round(float(sleep.average_quality), 2) if sleep.average_quality is not None else None},
        "activity": {"entries": int(activity.entries or 0), "total_minutes": int(activity.minutes or 0)},
        "habits": {"entries": habit_entries, "completed": int(habits.completed or 0), "completion_rate": round(float(habits.completed or 0) / habit_entries, 2) if habit_entries else 0.0},
    }


@router.get("/weekly", summary="Return the last seven days of wellness analytics")
def weekly_analytics(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _summary(db, current_user.id, 7)


@router.get("/monthly", summary="Return the last thirty days of wellness analytics")
def monthly_analytics(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _summary(db, current_user.id, 30)


@router.get("/mood", summary="Return aggregated mood, stress, and energy analytics")
def mood_analytics(days: int = Query(30, ge=7, le=365), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _summary(db, current_user.id, days)["mood"] | {"period_days": days}


@router.get("/sleep", summary="Return aggregated sleep analytics")
def sleep_analytics(days: int = Query(30, ge=7, le=365), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _summary(db, current_user.id, days)["sleep"] | {"period_days": days}


@router.get("/habits", summary="Return aggregated habit completion analytics")
def habit_analytics(days: int = Query(30, ge=7, le=365), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return _summary(db, current_user.id, days)["habits"] | {"period_days": days}


ReportPeriod = Literal["weekly", "monthly", "custom"]


class ReportInterpretationRequest(BaseModel):
    period: ReportPeriod = "weekly"
    start: date | None = None
    end: date | None = None
    consent_to_ai_processing: bool


def _report_range(period, start, end):
    today = datetime.now(timezone.utc).date()
    if period != "custom":
        end = today
        start = today - timedelta(days=6 if period == "weekly" else 29)
    if start is None or end is None or not start <= end <= today or (end - start).days >= 366:
        raise HTTPException(status_code=422, detail="Choose an inclusive date range of up to 366 days ending today or earlier.")
    return start, end


@router.get("/report", summary="Build a personalised wellbeing report over inclusive UTC dates")
def wellbeing_report(
    include_journal_themes: bool = False,
    period: ReportPeriod = "weekly",
    start: date | None = None,
    end: date | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return build_report(db, current_user.id, *_report_range(period, start, end), include_journal_themes=include_journal_themes)


@router.post("/report/interpretation", summary="Interpret aggregate report statistics with explicit AI consent")
def wellbeing_report_interpretation(
    data: ReportInterpretationRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not data.consent_to_ai_processing:
        raise HTTPException(status_code=400, detail="Consent is required before sharing report statistics with the AI provider.")
    report = build_report(db, current_user.id, *_report_range(data.period, data.start, data.end))
    return {"interpretation": interpret_report(report)}
