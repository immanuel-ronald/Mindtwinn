"""Retrieve memory from owned source records without a second copy of user data."""
import re
import logging
import os
from calendar import month_name
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import case, or_, select

from ai.wellness_knowledge import terms
from app.models.activity import ActivityEntry
from app.models.companion import CompanionMessage
from app.models.emotion import EmotionEntry
from app.models.goal import Goal
from app.models.intelligence import CompanionMemoryNote
from app.models.habit import Habit, HabitLog
from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.sleep import SleepEntry
from app.models.user import User
from app.services.knowledge_index import embed, similarity
from app.services.personal_vectors import vectorize_rows
from app.services.wellness_embeddings import dense_similarity, local_encoder


COMMON_WORDS = terms("the and this that was were have had has what when where how about last think help feel feeling with from for can could would should you your show tell more into been want talked previously history")
logger = logging.getLogger(__name__)


MONTHS = {name.casefold(): index for index, name in enumerate(month_name) if index}
DATE_REQUEST = re.compile(
    r"\b(?:(?P<year>20\d{2})-(?P<month>0[1-9]|1[0-2])(?:-(?P<day>\d{2}))?"
    r"|(?P<name>" + "|".join(MONTHS) + r")\s+(?P<name_year>20\d{2}))\b",
    re.IGNORECASE,
)


def _date_bounds(match):
    year = int(match["year"] or match["name_year"])
    month = int(match["month"]) if match["month"] else MONTHS[match["name"].casefold()]
    try:
        start = date(year, month, int(match["day"] or 1))
    except ValueError:
        return None
    end = start + timedelta(days=1) if match["day"] else date(year + (month == 12), month % 12 + 1, 1)
    return start, end


def requested_period(query):
    matches = list(DATE_REQUEST.finditer(query))
    if not matches or (bounds := _date_bounds(matches[0])) is None:
        return query, None
    first = last = matches[0]
    if len(matches) >= 2:
        other = matches[1]
        connector = query[first.end():other.start()].strip().casefold()
        later = _date_bounds(other)
        if later and later[0] >= bounds[0] and connector in {"to", "through", "until", "and", ".."}:
            last = other
            bounds = bounds[0], later[1]
    return query[:first.start()] + " " + query[last.end():], bounds


def retrieve_memory(db, user, conversation_id, query):
    if not user.ai_memory_enabled:
        return []
    consent = db.execute(select(User.ai_memory_enabled).where(User.id == user.id).with_for_update()).scalar_one_or_none()
    if not consent:
        return []

    query, period = requested_period(query)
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
        ("memory note", CompanionMemoryNote, CompanionMemoryNote.created_at, (CompanionMemoryNote.content,),
         lambda row: {"excerpt": excerpt(row.content)}),
        ("emotion check-in", EmotionEntry, EmotionEntry.created_at, (EmotionEntry.label, EmotionEntry.note),
         lambda row: {"label": row.label, "intensity": row.intensity}),
        ("journal", JournalEntry, JournalEntry.created_at, (JournalEntry.title, JournalEntry.content),
         lambda row: {"title": row.title, "excerpt": excerpt(row.content)}),
        ("prior conversation", CompanionMessage, CompanionMessage.created_at, (CompanionMessage.content,),
         lambda row: {"excerpt": excerpt(row.content)}),
        ("goal", Goal, Goal.created_at, (Goal.title, Goal.description),
         lambda row: {"title": row.title, "current": row.current_value, "target": row.target_value, "completed": row.is_completed}),
        ("activity", ActivityEntry, ActivityEntry.occurred_at, (ActivityEntry.activity_type, ActivityEntry.category),
         lambda row: {"activity": row.activity_type, "minutes": row.duration_minutes}),
        ("habit", Habit, Habit.created_at, (Habit.name,),
         lambda row: {"habit": row.name, "frequency": row.target_frequency}),
    )
    candidates = []
    query_vector = embed(" ".join(words))
    dense_threshold = float(os.getenv("WELLNESS_MEMORY_DENSE_THRESHOLD", "0.32"))
    encoder = local_encoder()
    try:
        query_dense = encoder.encode([query])[0] if encoder else None
    except Exception as error:
        logger.warning("Personal query embedding unavailable (%s).", type(error).__name__)
        encoder, query_dense = None, None
    today = datetime.now(timezone.utc).date()

    def owned(model, timestamp):
        rows = db.query(model).filter(model.user_id == user.id)
        if user.ai_memory_cleared_at is not None:
            rows = rows.filter(model.created_at > user.ai_memory_cleared_at)
        if period:
            start, end = period
            if model is not HabitLog:
                start = datetime.combine(start, time.min, timezone.utc)
                end = datetime.combine(end, time.min, timezone.utc)
            rows = rows.filter(timestamp >= start, timestamp < end)
        return rows

    for kind, model, timestamp, fields, present in datasets:
        if not words:
            continue
        matches = [or_(*(field.ilike(f"%{word}%") for field in fields)) for word in words]
        score = sum(case((match, 1), else_=0) for match in matches)
        rows = owned(model, timestamp).with_for_update()
        if model is CompanionMessage:
            rows = rows.filter(
                CompanionMessage.conversation_id != conversation_id, CompanionMessage.role == "user",
                CompanionMessage.provider_consent.is_(True),
            )
        lexical = {row.id: (row, rank) for row, rank in rows.filter(or_(*matches)).add_columns(score)
                   .order_by(score.desc(), timestamp.desc()).limit(24)}
        nearby = rows.order_by(timestamp.desc(), model.id).limit(300 if encoder else 80).all()
        if encoder and len(nearby) == 300:
            nearby += rows.order_by(timestamp.asc(), model.id).limit(100).all()
        search_rows = list({row.id: row for row in nearby + [row for row, _ in lexical.values()]}.values())
        row_encoder = encoder
        try:
            vectors = vectorize_rows(db, model, user.id, search_rows, fields, row_encoder)
        except (RuntimeError, ValueError) as error:
            if not row_encoder:
                raise
            logger.warning("Personal record embedding unavailable (%s).", type(error).__name__)
            row_encoder = None
            vectors = vectorize_rows(db, model, user.id, search_rows, fields)
        for row, vector in zip(search_rows, vectors, strict=True):
            rank = lexical.get(row.id, (row, 0))[1]
            related = similarity(query_vector, vector["character"] if row_encoder else vector)
            semantic = dense_similarity(query_dense, vector["dense"]) if row_encoder else 0
            if not rank and related < .21 and (not row_encoder or semantic < dense_threshold):
                continue
            recorded = getattr(row, timestamp.key)
            age = max(0, (today - recorded.date()).days)
            relevance = min(rank, 3) * (.28 if row_encoder else 1) + related + 1.5 * semantic
            if model is CompanionMemoryNote:
                relevance += .4
            candidates.append((relevance + .12 / (1 + age / 30), recorded.isoformat(), {
                "record": kind, "date": recorded.date().isoformat(), "source_record_id": str(row.id),
                "source_type": model.__tablename__, "layer": "semantic" if model is CompanionMemoryNote else "episodic",
                "provenance": "user-stated record", "user_maintained_preference": model is CompanionMemoryNote,
                **present(row),
            }))

    if set(words) & terms("mood stress energy"):
        for row in owned(MoodEntry, MoodEntry.created_at).order_by(MoodEntry.created_at.desc()).limit(4):
            candidates.append((1, row.created_at.isoformat(), {"record": "mood check-in", "date": row.created_at.date().isoformat(), "mood": row.mood_score, "stress": row.stress_level}))
    if set(words) & terms("sleep slept insomnia bedtime awake"):
        for row in owned(SleepEntry, SleepEntry.wake_time).order_by(SleepEntry.wake_time.desc()).limit(4):
            candidates.append((1, row.wake_time.isoformat(), {"record": "sleep", "date": row.wake_time.date().isoformat(), "hours": row.sleep_duration_hours, "quality": row.sleep_quality}))
    if set(words) & terms("habit habits streak routine"):
        rows = owned(HabitLog, HabitLog.logged_on).order_by(HabitLog.logged_on.desc()).limit(4)
        for row in rows:
            candidates.append((1, row.logged_on.isoformat(), {"record": "habit log", "date": row.logged_on.isoformat(), "completed": row.completed}))

    candidates.sort(key=lambda item: (item[0], item[1]), reverse=True)
    result, seen = [], set()
    for _, _, entry in candidates:
        signature = (entry["record"], (entry.get("excerpt") or str(entry)).strip().casefold())
        if signature not in seen:
            result.append(entry)
            seen.add(signature)
        if len(result) == 6:
            break
    return result
