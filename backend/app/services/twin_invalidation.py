"""Mark stored findings stale when a source row is edited or removed."""
from datetime import datetime, timezone

from sqlalchemy import event, inspect, update

from app.models.activity import ActivityEntry
from app.models.digital_twin import DigitalTwin, DigitalTwinSnapshot
from app.models.emotion import EmotionEntry
from app.models.goal import Goal
from app.models.habit import Habit, HabitLog
from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.sleep import SleepEntry


def mark_stale(mapper, connection, source):
    connection.execute(update(DigitalTwinSnapshot).where(
        DigitalTwinSnapshot.user_id == source.user_id, DigitalTwinSnapshot.invalidated_at.is_(None),
    ).values(invalidated_at=datetime.now(timezone.utc)))
    connection.execute(update(DigitalTwin).where(DigitalTwin.user_id == source.user_id).values(twin_metadata={}))


def mark_changed(mapper, connection, source):
    if any(field.history.has_changes() for field in inspect(source).attrs):
        mark_stale(mapper, connection, source)


for source_model in (MoodEntry, JournalEntry, EmotionEntry, SleepEntry, ActivityEntry, Habit, HabitLog, Goal):
    event.listen(source_model, "after_delete", mark_stale)
    event.listen(source_model, "after_update", mark_changed)
