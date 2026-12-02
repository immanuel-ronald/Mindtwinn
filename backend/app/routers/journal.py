from uuid import UUID
from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database.dependencies import get_db
from app.models.user import User
from app.schemas.journal import (
    JournalCreate,
    JournalResponse,
    JournalSummary,
    JournalUpdate,
)
from app.services.journal_service import JournalService

router = APIRouter(
    prefix="/journal",
    tags=["Journal"]
)


@router.post(
    "",
    response_model=JournalResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new journal entry"
)
def create_journal(
    data: JournalCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return JournalService.create_entry(
        db=db,
        user_id=current_user.id,
        data=data
    )


@router.get(
    "/search",
    response_model=list[JournalResponse],
    status_code=status.HTTP_200_OK,
    summary="Search journal entries by query keyword or tag"
)
def search_journals(
    q: str | None = Query(default=None, description="Keyword search in title or content"),
    tag: str | None = Query(default=None, description="Filter by tag"),
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return JournalService.search_entries(
        db=db,
        user_id=current_user.id,
        query=q,
        tag=tag,
        skip=skip,
        limit=limit
    )


@router.get(
    "/recent",
    response_model=list[JournalSummary],
    status_code=status.HTTP_200_OK,
    summary="Get recent journal entries summary"
)
def get_recent_journals(
    limit: int = Query(default=5, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return JournalService.get_recent_entries(
        db=db,
        user_id=current_user.id,
        limit=limit
    )


@router.get(
    "",
    response_model=list[JournalResponse],
    status_code=status.HTTP_200_OK,
    summary="List all journal entries for current user"
)
def list_journals(
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return JournalService.list_entries(
        db=db,
        user_id=current_user.id,
        skip=skip,
        limit=limit
    )


@router.get(
    "/{journal_id}",
    response_model=JournalResponse,
    status_code=status.HTTP_200_OK,
    summary="Get a specific journal entry by ID"
)
def get_journal(
    journal_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return JournalService.get_entry(
        db=db,
        user_id=current_user.id,
        journal_id=journal_id
    )


@router.patch(
    "/{journal_id}",
    response_model=JournalResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a specific journal entry"
)
def update_journal(
    journal_id: UUID,
    data: JournalUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return JournalService.update_entry(
        db=db,
        user_id=current_user.id,
        journal_id=journal_id,
        data=data
    )


@router.put(
    "/{journal_id}",
    response_model=JournalResponse,
    status_code=status.HTTP_200_OK,
    summary="Update a specific journal entry"
)
def replace_journal(
    journal_id: UUID,
    data: JournalUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    return JournalService.update_entry(db=db, user_id=current_user.id, journal_id=journal_id, data=data)


@router.delete(
    "/{journal_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete a journal entry"
)
def delete_journal(
    journal_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    JournalService.delete_entry(
        db=db,
        user_id=current_user.id,
        journal_id=journal_id
    )
    return None
