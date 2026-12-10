"""Build a private date-range report using stored records only."""
import json
from datetime import datetime, time, timedelta, timezone
from statistics import mean

from fastapi import HTTPException

from ai.companion_provider import AIProviderError, AIProviderNotConfigured, AIProviderTimeout, get_companion_provider
from ai.wellness_knowledge import SOURCE_BY_KEY
from app.models.activity import ActivityEntry
from app.models.goal import Goal
from app.models.habit import Habit, HabitLog
from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.sleep import SleepEntry


def average(values):
    values = [value for value in values if value is not None]
    return round(mean(values), 2) if values else None


def utc_day(timestamp):
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=timezone.utc)
    return timestamp.astimezone(timezone.utc).date()


def trend(records, day, value, midpoint):
    daily = {}
    for row in records:
        if value(row) is not None:
            daily.setdefault(day(row), []).append(value(row))
    earlier = [mean(values) for date, values in daily.items() if date < midpoint]
    later = [mean(values) for date, values in daily.items() if date >= midpoint]
    return {
        "earlier": average(earlier),
        "later": average(later),
        "earlier_days": len(earlier),
        "later_days": len(later),
        "change": round(mean(later) - mean(earlier), 2) if min(len(earlier), len(later)) >= 3 else None,
    }


def build_report(db, user_id, start, end):
    start_time = datetime.combine(start, time.min, timezone.utc)
    end_time = datetime.combine(end + timedelta(days=1), time.min, timezone.utc)
    midpoint = start + timedelta(days=((end - start).days + 1) // 2)

    def owned(model):
        return db.query(model).filter(model.user_id == user_id)

    def during(model, timestamp):
        return owned(model).filter(timestamp >= start_time, timestamp < end_time).all()

    moods = during(MoodEntry, MoodEntry.created_at)
    journals = during(JournalEntry, JournalEntry.created_at)
    sleeps = during(SleepEntry, SleepEntry.wake_time)
    activities = during(ActivityEntry, ActivityEntry.occurred_at)
    habit_logs = owned(HabitLog).filter(HabitLog.logged_on.between(start, end)).all()
    habits = {row.id: row.name for row in owned(Habit).filter(Habit.created_at < end_time).all()}
    goals = owned(Goal).filter(
        Goal.created_at < end_time,
        (Goal.start_date.is_(None) | (Goal.start_date <= end)),
        (Goal.end_date.is_(None) | (Goal.end_date >= start)),
    ).order_by(Goal.created_at).all()

    habit_summary = {}
    for row in habit_logs:
        item = habit_summary.setdefault(row.habit_id, {"name": habits.get(row.habit_id, "Habit"), "logs": 0, "completed": 0})
        item["logs"] += 1
        item["completed"] += int(row.completed)

    statistics = {
        "mood": {"entries": len(moods), "mood_average": average([row.mood_score for row in moods]),
                 "stress_average": average([row.stress_level for row in moods]),
                 "energy_average": average([row.energy_level for row in moods])},
        "journal": {"entries": len(journals), "days_logged": len({utc_day(row.created_at) for row in journals})},
        "sleep": {"entries": len(sleeps), "hours_average": average([row.sleep_duration_hours for row in sleeps]),
                  "quality_average": average([row.sleep_quality for row in sleeps])},
        "habits": {"entries": len(habit_logs), "completed": sum(row.completed for row in habit_logs),
                   "by_habit": list(habit_summary.values())},
        "activity": {"entries": len(activities), "minutes": sum(row.duration_minutes for row in activities),
                     "days_logged": len({utc_day(row.occurred_at) for row in activities})},
        "goals": {"entries": len(goals), "currently_completed": sum(row.is_completed for row in goals),
                  "current_status": [{"title": row.title, "current": row.current_value, "target": row.target_value,
                                      "completed": row.is_completed} for row in goals]},
    }
    trends = {
        "mood": trend(moods, lambda row: utc_day(row.created_at), lambda row: row.mood_score, midpoint),
        "stress": trend(moods, lambda row: utc_day(row.created_at), lambda row: row.stress_level, midpoint),
        "sleep_hours": trend(sleeps, lambda row: utc_day(row.wake_time), lambda row: row.sleep_duration_hours, midpoint),
    }
    warnings = [f"No {label} records for this period." for label, values in statistics.items() if not values["entries"]]
    for label, item in trends.items():
        if item["change"] is None:
            warnings.append(f"{label.replace('_', ' ').capitalize()} trend needs at least three logged days in each half.")
    if goals:
        warnings.append("Goal progress shows the latest saved values. Historical goal updates are unavailable.")

    observations = []
    suggestions = []

    def suggest(key, basis):
        source = SOURCE_BY_KEY[key]
        suggestions.append({"basis": basis, "suggestion": source.suggestion, "title": source.title,
                            "url": source.url, "attribution": source.attribution})

    for label, item in trends.items():
        if item["change"] is not None:
            observations.append(
                f"{label.replace('_', ' ').capitalize()} daily mean: {item['earlier']:g} in the first half and "
                f"{item['later']:g} in the second ({item['earlier_days']} and {item['later_days']} logged days)."
            )
    if trends["sleep_hours"]["change"] is not None and trends["sleep_hours"]["change"] < -0.25:
        suggest("sleep", "Average recorded sleep was lower in the second half.")
    if trends["stress"]["change"] is not None and trends["stress"]["change"] > 0:
        suggest("stress", "Average recorded stress was higher in the second half.")
    if habit_logs and statistics["habits"]["completed"] < len(habit_logs):
        suggest("habits", f"You marked {statistics['habits']['completed']} of {len(habit_logs)} logged habit check-ins complete.")
    if activities:
        suggest("activity", f"You logged {statistics['activity']['minutes']} minutes of activity in the period.")
    if goals and not all(row.is_completed for row in goals):
        suggest("coping", "You have at least one goal in this period with an incomplete current status.")
    if not suggestions and (moods or journals or sleeps or habit_logs):
        suggest("coping", "Your records can help you identify one routine or activity worth repeating.")

    return {"start": start, "end": end, "statistics": statistics, "trends": trends,
            "observations": observations, "warnings": warnings, "suggestions": suggestions}


def interpret_report(report):
    if not report["observations"]:
        raise HTTPException(status_code=422, detail="There are too few logged days for an AI interpretation.")
    aggregates = {
        category: {key: value for key, value in values.items() if not isinstance(value, list)}
        for category, values in report["statistics"].items()
    }
    try:
        return get_companion_provider().generate_reply([
            {"role": "system", "content": (
                "Write a brief, exploratory wellness interpretation using only the supplied aggregate statistics. "
                "Explain what the two halves show and which days or values support it. Distinguish exploratory "
                "interpretation from facts, acknowledge gaps, and never infer causes, diagnoses or treatments. "
                "Do not add citations, lifestyle advice, or claims about unobserved records."
            )},
            {"role": "user", "content": json.dumps({
                "aggregates": aggregates, "trends": report["trends"], "data_limits": report["warnings"],
            })},
        ])[:1800]
    except AIProviderNotConfigured as error:
        raise HTTPException(status_code=503, detail="Report interpretation requires a configured AI provider.") from error
    except AIProviderTimeout as error:
        raise HTTPException(status_code=504, detail="The report interpretation timed out.") from error
    except AIProviderError as error:
        raise HTTPException(status_code=502, detail="The AI provider could not interpret the report.") from error
