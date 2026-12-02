from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import and_, func
from sqlalchemy.orm import Session

from app.models.habit import Habit, HabitLog


class HabitRepository:
    @staticmethod
    def create(db: Session, habit: Habit) -> Habit:
        db.add(habit)
        db.commit()
        db.refresh(habit)
        return habit

    @staticmethod
    def get_by_id(db: Session, habit_id: UUID) -> Habit | None:
        return db.query(Habit).filter(Habit.id == habit_id).first()

    @staticmethod
    def get_user_habits(db: Session, user_id: UUID, skip: int = 0, limit: int = 20):
        return (
            db.query(Habit)
            .filter(Habit.user_id == user_id)
            .order_by(Habit.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    @staticmethod
    def update(db: Session, habit: Habit, update_data: dict) -> Habit:
        for key, value in update_data.items():
            if value is not None:
                setattr(habit, key, value)
        db.commit()
        db.refresh(habit)
        return habit

    @staticmethod
    def delete(db: Session, habit: Habit) -> None:
        db.delete(habit)
        db.commit()

    @staticmethod
    def add_log(db: Session, log: HabitLog) -> HabitLog:
        db.add(log)
        db.commit()
        db.refresh(log)
        return log

    @staticmethod
    def list_logs(db: Session, habit_id: UUID, user_id: UUID):
        return (
            db.query(HabitLog)
            .filter(HabitLog.habit_id == habit_id)
            .filter(HabitLog.user_id == user_id)
            .order_by(HabitLog.created_at.desc())
            .all()
        )

    @staticmethod
    def get_habit_summary(db: Session, habit: Habit):
        total_logs = db.query(HabitLog).filter(HabitLog.habit_id == habit.id, HabitLog.user_id == habit.user_id).count()
        completed_logs = db.query(HabitLog).filter(HabitLog.habit_id == habit.id, HabitLog.user_id == habit.user_id, HabitLog.completed.is_(True)).count()
        completion_rate = (completed_logs / total_logs * 100) if total_logs else 0.0

        today = date.today()
        streak = 0
        for offset in range(0, 365):
            daily_date = today - timedelta(days=offset)
            exists = db.query(HabitLog).filter(HabitLog.habit_id == habit.id, HabitLog.user_id == habit.user_id, HabitLog.logged_on == daily_date, HabitLog.completed.is_(True)).first()
            if exists:
                streak += 1
            else:
                if streak > 0:
                    break
                if offset > 0:
                    break
        weekly_start = today - timedelta(days=7)
        weekly_count = db.query(HabitLog).filter(HabitLog.habit_id == habit.id, HabitLog.user_id == habit.user_id, HabitLog.logged_on >= weekly_start, HabitLog.completed.is_(True)).count()
        monthly_start = today - timedelta(days=30)
        monthly_count = db.query(HabitLog).filter(HabitLog.habit_id == habit.id, HabitLog.user_id == habit.user_id, HabitLog.logged_on >= monthly_start, HabitLog.completed.is_(True)).count()

        return {
            "habit_id": habit.id,
            "name": habit.name,
            "completion_rate": round(completion_rate, 2),
            "streak": streak,
            "weekly_performance": float(weekly_count),
            "monthly_performance": float(monthly_count),
        }
