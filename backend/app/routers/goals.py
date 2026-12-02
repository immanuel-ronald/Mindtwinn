from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database.dependencies import get_db
from app.models.user import User
from app.schemas.goal import GoalCreate, GoalProgress, GoalResponse, GoalUpdate
from app.services.goal_service import GoalService

router = APIRouter(prefix="/goals", tags=["Goals"])


@router.post("", response_model=GoalResponse, status_code=status.HTTP_201_CREATED, summary="Create a goal")
def create_goal(data: GoalCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return GoalService.create_goal(db, current_user.id, data)


@router.get("", response_model=list[GoalResponse], summary="List goals")
def list_goals(skip: int = Query(default=0, ge=0), limit: int = Query(default=20, ge=1, le=100), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return GoalService.list_goals(db, current_user.id, skip=skip, limit=limit)


@router.get("/progress", response_model=list[GoalProgress], summary="Progress for goals")
def goal_progress(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return GoalService.get_progress(db, current_user.id)


@router.patch("/{goal_id}", response_model=GoalResponse, summary="Update goal")
def update_goal(goal_id: UUID, data: GoalUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return GoalService.update_goal(db, current_user.id, goal_id, data)


@router.delete("/{goal_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete goal")
def delete_goal(goal_id: UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    GoalService.delete_goal(db, current_user.id, goal_id)
    return None
