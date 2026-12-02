from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database.dependencies import get_db
from app.models.user import User
from app.schemas.habit import HabitCreate, HabitLogCreate, HabitLogResponse, HabitResponse, HabitSummary, HabitUpdate
from app.services.habit_service import HabitService

router = APIRouter(prefix="/habits", tags=["Habits"])


@router.post("", response_model=HabitResponse, status_code=status.HTTP_201_CREATED, summary="Create habit")
def create_habit(data: HabitCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return HabitService.create_habit(db, current_user.id, data)


@router.get("", response_model=list[HabitResponse], summary="List habits")
def list_habits(skip: int = Query(default=0, ge=0), limit: int = Query(default=20, ge=1, le=100), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return HabitService.list_habits(db, current_user.id, skip=skip, limit=limit)


@router.get("/summary", response_model=list[HabitSummary], summary="Habit summary")
def habit_summary(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return HabitService.get_summary(db, current_user.id)


@router.patch("/{habit_id}", response_model=HabitResponse, summary="Update habit")
def update_habit(habit_id: UUID, data: HabitUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return HabitService.update_habit(db, current_user.id, habit_id, data)


@router.delete("/{habit_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete habit")
def delete_habit(habit_id: UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    HabitService.delete_habit(db, current_user.id, habit_id)
    return None


@router.post("/{habit_id}/logs", response_model=HabitLogResponse, summary="Log a habit completion")
def log_habit(habit_id: UUID, data: HabitLogCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return HabitService.add_log(db, current_user.id, habit_id, data)


@router.get("/{habit_id}/logs", response_model=list[HabitLogResponse], summary="List habit logs")
def list_habit_logs(habit_id: UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return HabitService.list_logs(db, current_user.id, habit_id)


