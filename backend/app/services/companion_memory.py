"""Retrieve memory from owned source records without a second copy of user data."""
import re

from sqlalchemy import or_

from ai.wellness_knowledge import terms
from app.models.activity import ActivityEntry
from app.models.companion import CompanionMessage
from app.models.goal import Goal
from app.models.habit import Habit, HabitLog
from app.models.insight import Insight
from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.sleep import SleepEntry


COMMON_WORDS = terms("the and this that was were have had has what when where how about last think help feel feeling with from for can could would should you your show tell more into been want talked previously history")


def retrieve_memory(db, user, conversation_id, query):
    if not user.ai_memory_enabled:
        return []

    words = sorted(
        (word for word in terms(query) - COMMON_WORDS if len(word) <= 48),
        key=lambda word: (-len(word), word),
    )[:12]
    pattern = re.compile("|".join(re.escape(word) for word in words), re.IGNORECASE) if words else None

    def excerpt(text):
        match = pattern.search(text) if pattern else None
        start = max(0, match.start() - 90) if match else 0
        return text[start:start + 300]
    datasets = (
        ("journal", JournalEntry, JournalEntry.created_at, (JournalEntry.title, JournalEntry.content),
         lambda row: {"title": row.title, "excerpt": excerpt(row.content)}),
        ("prior conversation", CompanionMessage, CompanionMessage.created_at, (CompanionMessage.content,),
         lambda row: {"excerpt": excerpt(row.content)}),
        ("goal", Goal, Goal.created_at, (Goal.title, Goal.description),
         lambda row: {"title": row.title, "current": row.current_value, "target": row.target_value, "completed": row.is_completed}),
        ("Twin insight", Insight, Insight.created_at, (Insight.title, Insight.category),
         lambda row: {"title": row.title, "observation": row.description[:250], "confidence": row.confidence}),
        ("activity", ActivityEntry, ActivityEntry.occurred_at, (ActivityEntry.activity_type, ActivityEntry.category),
         lambda row: {"activity": row.activity_type, "minutes": row.duration_minutes}),
        ("habit", Habit, Habit.created_at, (Habit.name,),
         lambda row: {"habit": row.name, "frequency": row.target_frequency}),
    )
    candidates = []

    def owned(model):
        rows = db.query(model).filter(model.user_id == user.id)
        if user.ai_memory_cleared_at is not None:
            rows = rows.filter(model.created_at > user.ai_memory_cleared_at)
        return rows

    for kind, model, timestamp, fields, present in datasets:
        if not words or (kind == "Twin insight" and user.ai_memory_cleared_at is not None):
            continue
        rows = owned(model).filter(or_(*(field.ilike(f"%{word}%") for field in fields for word in words)))
        if model is CompanionMessage:
            rows = rows.filter(
                CompanionMessage.conversation_id != conversation_id, CompanionMessage.role == "user",
                CompanionMessage.provider_consent.is_(True),
            )
        for row in rows.order_by(timestamp.desc()).limit(16):
            content = present(row)
            score = sum(word in " ".join(str(getattr(row, field.key) or "") for field in fields).casefold() for word in words)
            recorded = getattr(row, timestamp.key)
            candidates.append((score, recorded.isoformat(), {"record": kind, "date": recorded.date().isoformat(), **content}))

    if set(words) & terms("mood stress energy"):
        for row in owned(MoodEntry).order_by(MoodEntry.created_at.desc()).limit(4):
            candidates.append((1, row.created_at.isoformat(), {"record": "mood check-in", "date": row.created_at.date().isoformat(), "mood": row.mood_score, "stress": row.stress_level}))
    if set(words) & terms("sleep slept insomnia bedtime awake"):
        for row in owned(SleepEntry).order_by(SleepEntry.wake_time.desc()).limit(4):
            candidates.append((1, row.wake_time.isoformat(), {"record": "sleep", "date": row.wake_time.date().isoformat(), "hours": row.sleep_duration_hours, "quality": row.sleep_quality}))
    if set(words) & terms("habit habits streak routine"):
        rows = owned(HabitLog).order_by(HabitLog.logged_on.desc()).limit(4)
        for row in rows:
            candidates.append((1, row.logged_on.isoformat(), {"record": "habit log", "date": row.logged_on.isoformat(), "completed": row.completed}))

    candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
    return [entry for _, _, entry in candidates[:6]]
