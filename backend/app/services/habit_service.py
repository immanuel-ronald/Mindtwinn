from datetime import date
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.habit import Habit, HabitLog
from app.repositories.habit_repository import HabitRepository
from app.schemas.habit import HabitCreate, HabitLogCreate, HabitUpdate
from app.services.digital_twin_service import DigitalTwinService


class HabitService:
    @staticmethod
    def create_habit(db: Session, user_id: UUID, data: HabitCreate) -> Habit:
        habit = Habit(user_id=user_id, name=data.name, description=data.description, target_frequency=data.target_frequency, target_count=data.target_count)
        created = HabitRepository.create(db, habit)
        DigitalTwinService.refresh_user_twin(db, user_id)
        return created

    @staticmethod
    def get_habit(db: Session, user_id: UUID, habit_id: UUID) -> Habit:
        habit = HabitRepository.get_by_id(db, habit_id)
        if not habit or habit.user_id != user_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Habit not found")
        return habit

    @staticmethod
    def list_habits(db: Session, user_id: UUID, skip: int = 0, limit: int = 20):
        return HabitRepository.get_user_habits(db, user_id, skip=skip, limit=limit)

    @staticmethod
    def update_habit(db: Session, user_id: UUID, habit_id: UUID, data: HabitUpdate) -> Habit:
        habit = HabitService.get_habit(db, user_id, habit_id)
        update_data = data.model_dump(exclude_unset=True)
        updated = HabitRepository.update(db, habit, update_data)
        DigitalTwinService.refresh_user_twin(db, user_id)
        return updated

    @staticmethod
    def delete_habit(db: Session, user_id: UUID, habit_id: UUID) -> None:
        habit = HabitService.get_habit(db, user_id, habit_id)
        HabitRepository.delete(db, habit)
        DigitalTwinService.refresh_user_twin(db, user_id)

    @staticmethod
    def add_log(db: Session, user_id: UUID, habit_id: UUID, data: HabitLogCreate) -> HabitLog:
        HabitService.get_habit(db, user_id, habit_id)
        logged_on = data.logged_on or date.today()
        log = HabitLog(user_id=user_id, habit_id=habit_id, completed=data.completed, logged_on=logged_on, note=data.note)
        created = HabitRepository.add_log(db, log)
        DigitalTwinService.refresh_user_twin(db, user_id)
        return created

    @staticmethod
    def list_logs(db: Session, user_id: UUID, habit_id: UUID):
        HabitService.get_habit(db, user_id, habit_id)
        return HabitRepository.list_logs(db, habit_id, user_id)

    @staticmethod
    def get_summary(db: Session, user_id: UUID):
        habits = HabitRepository.get_user_habits(db, user_id)
        return [HabitRepository.get_habit_summary(db, habit) for habit in habits]
