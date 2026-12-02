from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database.dependencies import get_db
from app.models.user import User
from app.schemas.sleep import SleepCreate, SleepResponse, SleepSummary, SleepUpdate
from app.services.sleep_service import SleepService

router = APIRouter(prefix="/sleep", tags=["Sleep"])


@router.post("", response_model=SleepResponse, status_code=status.HTTP_201_CREATED, summary="Log sleep")
def create_sleep(data: SleepCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return SleepService.create_entry(db, current_user.id, data)


@router.get("", response_model=list[SleepResponse], summary="List sleep entries")
def list_sleep(skip: int = Query(default=0, ge=0), limit: int = Query(default=20, ge=1, le=100), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return SleepService.list_entries(db, current_user.id, skip=skip, limit=limit)


@router.get("/summary", response_model=SleepSummary, summary="Sleep summary")
def sleep_summary(days: int = Query(default=30, ge=1, le=365), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return SleepService.get_summary(db, current_user.id, days=days)


@router.patch("/{sleep_id}", response_model=SleepResponse, summary="Update sleep entry")
def update_sleep(sleep_id: UUID, data: SleepUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return SleepService.update_entry(db, current_user.id, sleep_id, data)


@router.delete("/{sleep_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete sleep entry")
def delete_sleep(sleep_id: UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    SleepService.delete_entry(db, current_user.id, sleep_id)
    return None
