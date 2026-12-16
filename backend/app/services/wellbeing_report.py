"""Build a private date-range report using stored records only."""
import json
from collections import Counter
from datetime import datetime, time, timedelta, timezone
from statistics import mean

from fastapi import HTTPException

from ai.companion_provider import AIProviderError, AIProviderNotConfigured, AIProviderRateLimited, AIProviderTimeout, get_companion_provider
from ai.trends import BehaviorTrendAnalyzer
from ai.wellness_knowledge import SOURCE_BY_KEY
from app.models.activity import ActivityEntry
from app.models.emotion import EmotionEntry
from app.models.goal import Goal, GoalProgressEntry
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


def build_report(db, user_id, start, end, include_journal_themes=False):
    start_time = datetime.combine(start, time.min, timezone.utc)
    end_time = datetime.combine(end + timedelta(days=1), time.min, timezone.utc)
    prior_start = start_time - min(end_time - start_time, start_time - datetime.min.replace(tzinfo=timezone.utc))
    midpoint = start + timedelta(days=((end - start).days + 1) // 2)

    def owned(model):
        return db.query(model).filter(model.user_id == user_id)

    def during(model, timestamp):
        return owned(model).filter(timestamp >= start_time, timestamp < end_time).all()

    moods = during(MoodEntry, MoodEntry.created_at)
    journals = during(JournalEntry, JournalEntry.created_at)
    emotions = during(EmotionEntry, EmotionEntry.created_at)
    emotion_counts = Counter(row.label for row in emotions)
    journal_tags = Counter()
    if include_journal_themes:
        for row in journals:
            journal_tags.update(set(tag for tag in (row.tags or []) if isinstance(tag, str) and tag.strip()))
    journal_themes = [{"label": tag, "entries": count} for tag, count in journal_tags.most_common(8)]
    sleeps = during(SleepEntry, SleepEntry.wake_time)
    activities = during(ActivityEntry, ActivityEntry.occurred_at)
    habit_logs = owned(HabitLog).filter(HabitLog.logged_on.between(start, end)).all()
    habits = {row.id: row.name for row in owned(Habit).filter(Habit.created_at < end_time).all()}
    goals = owned(Goal).filter(
        Goal.created_at < end_time,
        (Goal.start_date.is_(None) | (Goal.start_date <= end)),
        (Goal.end_date.is_(None) | (Goal.end_date >= start)),
    ).order_by(Goal.created_at).all()

    progression = {}
    if goals:
        milestones = db.query(GoalProgressEntry).filter(
            GoalProgressEntry.goal_id.in_([goal.id for goal in goals]),
            GoalProgressEntry.recorded_at >= start_time, GoalProgressEntry.recorded_at < end_time,
        ).order_by(GoalProgressEntry.recorded_at, GoalProgressEntry.id).all()
        for entry in milestones:
            progression.setdefault(entry.goal_id, []).append(entry)

    habit_summary = {}
    for row in habit_logs:
        item = habit_summary.setdefault(row.habit_id, {"name": habits.get(row.habit_id, "Habit"), "logs": 0, "completed": 0})
        item["logs"] += 1
        item["completed"] += int(row.completed)

    statistics = {
        "mood": {"entries": len(moods), "mood_average": average([row.mood_score for row in moods]),
                 "stress_average": average([row.stress_level for row in moods]),
                 "energy_average": average([row.energy_level for row in moods])},
        "emotions": {"entries": len(emotions), "labels": [{"label": label, "entries": count} for label, count in emotion_counts.most_common(8)]},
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
    previous_moods = owned(MoodEntry).filter(MoodEntry.created_at >= prior_start, MoodEntry.created_at < start_time).all()
    previous_sleep = owned(SleepEntry).filter(SleepEntry.wake_time >= prior_start, SleepEntry.wake_time < start_time).all()
    previous_period = {
        "mood": trend(previous_moods + moods, lambda row: utc_day(row.created_at), lambda row: row.mood_score, start),
        "stress": trend(previous_moods + moods, lambda row: utc_day(row.created_at), lambda row: row.stress_level, start),
        "sleep_hours": trend(previous_sleep + sleeps, lambda row: utc_day(row.wake_time), lambda row: row.sleep_duration_hours, start),
    }
    daily = BehaviorTrendAnalyzer.build_daily_series(
        moods=[{"created_at": row.created_at, "mood_score": row.mood_score, "stress_level": row.stress_level,
                "energy_level": row.energy_level} for row in moods],
        sleeps=[{"wake_time": row.wake_time, "sleep_duration_hours": row.sleep_duration_hours,
                 "sleep_quality": row.sleep_quality} for row in sleeps],
        activities=[{"occurred_at": row.occurred_at, "duration_minutes": row.duration_minutes,
                     "intensity": row.intensity} for row in activities],
        journals=[],  # Raw writing and inferred journal tone are outside this report's association inputs.
        habit_logs=[{"logged_on": row.logged_on, "completed": row.completed} for row in habit_logs],
        days=(end - start).days + 1, as_of=end,
    )
    associations = [item for item in BehaviorTrendAnalyzer.compute_cross_dimension_correlations(daily)
                    if item["status"] == "observed"]
    dated = {item["date"] for item in daily}
    dated.update(utc_day(row.created_at).isoformat() for row in journals + emotions)
    overview = f"You logged wellness information on {len(dated)} of {(end - start).days + 1} days."
    warnings = [f"No {label} records for this period." for label, values in statistics.items() if not values["entries"]]
    for label, item in trends.items():
        if item["change"] is None:
            warnings.append(f"{label.replace('_', ' ').capitalize()} trend needs at least three logged days in each half.")
    if not associations:
        warnings.append("No associations met the minimum paired-day and variation requirements.")
    if goals:
        warnings.append("Current goal status may include later changes. In-period progression uses updates recorded since goal history was enabled.")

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
    for label, item in previous_period.items():
        if item["change"] is not None:
            observations.append(
                f"{label.replace('_', ' ').capitalize()} daily mean: {item['earlier']:g} in the preceding period "
                f"and {item['later']:g} in this period ({item['earlier_days']} and {item['later_days']} logged days)."
            )
    if all(item["change"] is None for item in previous_period.values()):
        warnings.append("Comparison with the preceding period needs at least three logged days in each period.")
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

    goal_changes = []
    for goal in goals:
        updates = progression.get(goal.id, [])
        if len(updates) >= 2:
            first, last = updates[0], updates[-1]
            goal_changes.append({
                "title": goal.title, "first": first.current_value, "last": last.current_value,
                "first_date": utc_day(first.recorded_at).isoformat(), "last_date": utc_day(last.recorded_at).isoformat(),
                "updates": len(updates),
            })
    return {"goal_progression": goal_changes, "start": start, "end": end, "overview": overview, "statistics": statistics, "trends": trends,
            "journal_themes": journal_themes, "associations": associations,
            "previous_period": previous_period, "observations": observations, "warnings": warnings, "suggestions": suggestions}


def interpret_report(report):
    if not report["observations"]:
        raise HTTPException(status_code=422, detail="There are too few logged days for an AI interpretation.")
    aggregates = {
        category: {key: value for key, value in values.items() if isinstance(value, (int, float)) or value is None}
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
                "aggregates": aggregates, "trends": report["trends"], "previous_period": report["previous_period"], "data_limits": report["warnings"],
            })},
        ])[:1800]
    except AIProviderNotConfigured as error:
        raise HTTPException(status_code=503, detail="Report interpretation requires a configured AI provider.") from error
    except AIProviderRateLimited as error:
        headers = {"Retry-After": error.retry_after} if error.retry_after else None
        raise HTTPException(status_code=429, detail="The AI provider is busy. Wait a moment and retry.", headers=headers) from error
    except AIProviderTimeout as error:
        raise HTTPException(status_code=504, detail="The report interpretation timed out.") from error
    except AIProviderError as error:
        raise HTTPException(status_code=502, detail="The AI provider could not interpret the report.") from error
