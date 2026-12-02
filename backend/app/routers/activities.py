from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database.dependencies import get_db
from app.models.user import User
from app.schemas.activity import ActivityCreate, ActivityResponse, ActivityUpdate
from app.services.activity_service import ActivityService

router = APIRouter(prefix="/activities", tags=["Activities"])


@router.post("", response_model=ActivityResponse, status_code=status.HTTP_201_CREATED, summary="Log an activity")
def create_activity(data: ActivityCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return ActivityService.create_entry(db, current_user.id, data)


@router.get("", response_model=list[ActivityResponse], summary="List activities")
def list_activities(skip: int = Query(default=0, ge=0), limit: int = Query(default=20, ge=1, le=100), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return ActivityService.list_entries(db, current_user.id, skip=skip, limit=limit)


@router.get("/summary", summary="Activity summary")
def activity_summary(days: int = Query(default=30, ge=1, le=365), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return ActivityService.get_summary(db, current_user.id, days=days)


@router.patch("/{activity_id}", response_model=ActivityResponse, summary="Update activity")
def update_activity(activity_id: UUID, data: ActivityUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return ActivityService.update_entry(db, current_user.id, activity_id, data)


@router.delete("/{activity_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete activity")
def delete_activity(activity_id: UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    ActivityService.delete_entry(db, current_user.id, activity_id)
    return None
