from uuid import UUID
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database.dependencies import get_db
from app.models.user import User
from app.schemas.mood import (
    MoodCreate,
    MoodResponse,
    MoodStats,
    MoodUpdate,
)
from app.services.mood_service import MoodService

router = APIRouter(
    prefix="/mood",
    tags=["Mood"]
)


@router.post(
    "",
    response_model=MoodResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Log a mood entry"
)
def create_mood(
    data: MoodCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return MoodService.create_entry(
        db=db,
        user_id=current_user.id,
        data=data
    )


@router.get(
    "/stats",
    response_model=MoodStats,
    status_code=status.HTTP_200_OK,
    summary="Get user mood & health statistics over a time period"
)
def get_mood_stats(
    days: int = Query(default=30, ge=1, le=365, description="Number of days back to aggregate"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return MoodService.get_stats(
        db=db,
        user_id=current_user.id,
        days=days
    )


@router.get(
    "",
    response_model=list[MoodResponse],
    status_code=status.HTTP_200_OK,
    summary="List all mood entries for current user"
)
def list_moods(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return MoodService.list_entries(
        db=db,
        user_id=current_user.id,
        skip=skip,
        limit=limit
    )


@router.get(
    "/{mood_id}",
    response_model=MoodResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a specific mood entry by ID"
)
def get_mood(
    mood_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return MoodService.get_entry(
        db=db,
        user_id=current_user.id,
        mood_id=mood_id
    )


@router.put(
    "/{mood_id}",
    response_model=MoodResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a specific mood entry"
)
def update_mood(
    mood_id: UUID,
    data: MoodUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return MoodService.update_entry(
        db=db,
        user_id=current_user.id,
        mood_id=mood_id,
        data=data
    )


@router.delete(
    "/{mood_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a mood entry"
)
def delete_mood(
    mood_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    MoodService.delete_entry(
        db=db,
        user_id=current_user.id,
        mood_id=mood_id
    )
    return None
