from datetime import datetime, timedelta, timezone

from app.database.base import Base
from app.database.database import SessionLocal, engine
from app.models.activity import ActivityEntry
from app.models.goal import Goal
from app.models.habit import Habit, HabitLog
from app.models.journal import JournalEntry
from app.models.intelligence import CompanionMemoryNote
from app.models.mood import MoodEntry
from app.models.sleep import SleepEntry
from app.models.user import User
from app.utils.security import hash_password



def seed_demo() -> None:
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == "demo@example.com").first()
        if user is None:
            user = User(full_name="MindTwin Demo", email="demo@example.com", password_hash=hash_password("DemoPassword123!"))
            db.add(user)
            db.flush()

        habit = db.query(Habit).filter(Habit.user_id == user.id, Habit.name == "Daily movement").first()
        if habit is None:
            habit = Habit(user_id=user.id, name="Daily movement", target_frequency="weekly", target_count=4)
            db.add(habit)
            db.flush()

        today = datetime.now(timezone.utc).replace(hour=0, minute=0, second=0, microsecond=0)
        for days_ago in range(89, -1, -1):
            day = today - timedelta(days=days_ago)
            if not db.query(MoodEntry).filter(MoodEntry.user_id == user.id, MoodEntry.created_at >= day, MoodEntry.created_at < day + timedelta(days=1)).first():
                score = 5 + ((89 - days_ago) % 5)
                db.add(MoodEntry(user_id=user.id, created_at=day, mood_score=score, stress_level=max(1, 8 - score), energy_level=min(10, score), note="Demo wellness record", tags=["demo"]))
                db.add(JournalEntry(user_id=user.id, created_at=day, title="Demo reflection", content="I felt calm and productive while building healthy routines.", tags=["demo", "reflection"], is_private=True, sentiment_analysis={"sentiment_label": "positive", "compound_score": 0.5, "emotions": ["calm", "productivity"]}))
                db.add(SleepEntry(user_id=user.id, sleep_duration_hours=6.5 + (days_ago % 3) * 0.5, sleep_quality=6 + (days_ago % 4), bedtime=day - timedelta(hours=7), wake_time=day, interruptions=days_ago % 2))
                db.add(ActivityEntry(user_id=user.id, activity_type="walking", duration_minutes=20 + (days_ago % 4) * 10, intensity=4 + (days_ago % 4), occurred_at=day))
                db.add(HabitLog(user_id=user.id, habit_id=habit.id, completed=days_ago % 3 != 0, logged_on=day.date()))

        if not db.query(Goal).filter(Goal.user_id == user.id, Goal.title == "Exercise consistently").first():
            db.add(Goal(user_id=user.id, title="Exercise consistently", target_value="4", current_value=3, target_type="weekly"))
        preference = "My favourite calming bedtime activity is sketching lighthouses."
        if not db.query(CompanionMemoryNote).filter_by(user_id=user.id, content=preference).first():
            db.add(CompanionMemoryNote(user_id=user.id, content=preference))
        db.commit()
        print("Seeded demo user: demo@example.com / DemoPassword123!")
    finally:
        db.close()


if __name__ == "__main__":
    seed_demo()
