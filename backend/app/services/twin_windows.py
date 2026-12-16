"""Deterministic UTC calendar windows over recorded wellness observations."""
from datetime import datetime, time, timedelta, timezone
from statistics import mean, pstdev

from ai.trends import BehaviorTrendAnalyzer
from app.models.activity import ActivityEntry
from app.models.emotion import EmotionEntry
from app.models.goal import Goal, GoalProgressEntry
from app.models.habit import HabitLog
from app.models.mood import MoodEntry
from app.models.sleep import SleepEntry


def day_of(timestamp):
    return timestamp.replace(tzinfo=timestamp.tzinfo or timezone.utc).astimezone(timezone.utc).date()


def wellness_windows(db, user_id, today=None):
    today = today or datetime.now(timezone.utc).date()
    first = today - timedelta(days=179)
    lower = datetime.combine(first, time.min, timezone.utc)
    upper = datetime.combine(today + timedelta(days=1), time.min, timezone.utc)

    def owned(model, field, start=lower, end=upper):
        return db.query(model).filter(model.user_id == user_id, field >= start, field < end).all()

    moods = owned(MoodEntry, MoodEntry.created_at)
    sleep = owned(SleepEntry, SleepEntry.wake_time)
    activity = owned(ActivityEntry, ActivityEntry.occurred_at)
    habits = owned(HabitLog, HabitLog.logged_on, first, today + timedelta(days=1))
    emotions = owned(EmotionEntry, EmotionEntry.created_at)
    changes = db.query(GoalProgressEntry).join(Goal).filter(
        Goal.user_id == user_id, GoalProgressEntry.recorded_at >= lower, GoalProgressEntry.recorded_at < upper,
    ).order_by(GoalProgressEntry.recorded_at, GoalProgressEntry.id).all()

    entries = BehaviorTrendAnalyzer.build_daily_series(
        moods=[{"created_at": x.created_at, "mood_score": x.mood_score} for x in moods],
        sleeps=[{"wake_time": x.wake_time, "sleep_duration_hours": x.sleep_duration_hours} for x in sleep],
        activities=[{"occurred_at": x.occurred_at, "duration_minutes": x.duration_minutes} for x in activity],
        habit_logs=[{"logged_on": x.logged_on, "completed": x.completed} for x in habits],
        journals=[], days=180, as_of=today,
    )
    goal_changes, last = {}, {}
    for update in changes:
        previous = last.get(update.goal_id)
        last[update.goal_id] = update
        if previous is None or previous.target_value != update.target_value:
            continue
        try:
            target = float(update.target_value)
        except ValueError:
            continue
        if 0 < target < float("inf"):
            goal_changes.setdefault(day_of(update.recorded_at).isoformat(), []).append(
                (update.current_value - previous.current_value) / target * 100,
            )
    for row in entries:
        if row["date"] in goal_changes:
            row["goal_change"] = mean(goal_changes[row["date"]])

    def window(start, end, days):
        selected = [row for row in entries if start.isoformat() <= row["date"] <= end.isoformat()]
        duration = [row["sleep_hours"] for row in selected if row.get("sleep_hours") is not None]
        mood = [row["mood_avg"] for row in selected if row.get("mood_avg") is not None]
        habit = [row["habit_completion_rate"] for row in selected if row.get("habit_completion_rate") is not None]
        active = [row for row in selected if row["activity_logged"]]
        goal_days = [values for day, values in goal_changes.items() if start.isoformat() <= day <= end.isoformat()]
        emotional = {}
        for entry in emotions:
            date = day_of(entry.created_at)
            if start <= date <= end:
                emotional.setdefault(entry.label, set()).add(date)
        theme_days = len(set().union(*emotional.values()))
        metrics = {
            "mood_average": (mean(mood) if len(mood) >= 3 else None, len(mood), "Average of daily mood means."),
            "mood_variability": (pstdev(mood) if len(mood) >= 3 else None, len(mood), "Population standard deviation of daily mood means."),
            "sleep_hours": (mean(duration) if len(duration) >= 3 else None, len(duration), "Average recorded duration per day."),
            "sleep_variability_hours": (pstdev(duration) if len(duration) >= 3 else None, len(duration), "Lower variation indicates more consistent recorded durations."),
            "habit_adherence": (mean(habit) * 100 if len(habit) >= 3 else None, len(habit), "Average daily completion percentage across logged check-ins."),
            "activity_logged_days": (len(active) if active else None, len(active), "Days with activity logs."),
            "goal_change_percentage_points": (mean(map(mean, goal_days)) if goal_days else None, len(goal_days), "Mean daily change as a percentage of stable numeric targets for recorded goal updates."),
            "recurring_emotions": (sorted(label for label, dates in emotional.items() if len(dates) >= 3), theme_days, "Labels recorded on at least three distinct days."),
        }
        return {
            "start": start.isoformat(), "end": end.isoformat(), "days": days,
            "findings": {
                key: {"value": round(value, 2) if isinstance(value, (int, float)) else value, "observations": count,
                      "coverage": round(count / days, 3), "interpretation": interpretation,
                      "limitations": "Self-reported or logged observations only. Missing days are excluded."}
                for key, (value, count, interpretation) in metrics.items()
            },
            "associations": BehaviorTrendAnalyzer.compute_cross_dimension_correlations(selected, minimum_pairs=10),
        }

    result = []
    for days in (7, 30, 90):
        start = today - timedelta(days=days - 1)
        recent = window(start, today, days)
        previous = window(start - timedelta(days=days), start - timedelta(days=1), days)
        changes_result = {}
        for name, item in recent["findings"].items():
            old = previous["findings"][name]
            if isinstance(item["value"], (int, float)) and isinstance(old["value"], (int, float)):
                changes_result[name] = round(item["value"] - old["value"], 2)
        result.append({"current": recent, "previous": previous, "changes": changes_result})
    return result
