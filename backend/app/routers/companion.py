from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database.dependencies import get_db
from app.models.intelligence import CompanionMemoryNote, PersonalMemoryVector
from app.models.user import User
from app.schemas.companion import (
    CompanionConversationCreate,
    CompanionConversationResponse,
    CompanionMemorySettings,
    CompanionMessageCreate,
    CompanionMessageResponse,
    CompanionSendResponse,
)
from app.services.companion_memory import retrieve_memory
from app.services.knowledge_index import search_knowledge
from app.services.companion_service import CompanionService


router = APIRouter(prefix="/companion", tags=["Companion"])


@router.get("/status")
def companion_status(current_user: User = Depends(get_current_user)):
    return CompanionService.get_status()


@router.get("/memory", response_model=CompanionMemorySettings)
def get_memory_settings(current_user: User = Depends(get_current_user)):
    return {"enabled": current_user.ai_memory_enabled}


@router.put("/memory", response_model=CompanionMemorySettings)
def set_memory_settings(
    data: CompanionMemorySettings,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.ai_memory_enabled = data.enabled
    db.flush()
    if not data.enabled:
        db.query(PersonalMemoryVector).filter_by(user_id=current_user.id).delete()
    db.commit()
    return {"enabled": data.enabled}


@router.delete("/memory", status_code=status.HTTP_204_NO_CONTENT)
def clear_memory(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.query(CompanionMemoryNote).filter_by(user_id=current_user.id).delete()
    db.query(PersonalMemoryVector).filter_by(user_id=current_user.id).delete()
    current_user.ai_memory_enabled = False
    current_user.ai_memory_cleared_at = datetime.now(timezone.utc)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


class MemoryNoteInput(BaseModel):
    content: str = Field(min_length=1, max_length=600, pattern=r"\S")


def note_for_user(db, user, note_id):
    note = db.query(CompanionMemoryNote).filter_by(user_id=user.id, id=note_id).first()
    if note is None:
        raise HTTPException(status_code=404, detail="Memory note not found.")
    return note


@router.get("/memory/notes")
def memory_notes(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(CompanionMemoryNote).filter_by(user_id=current_user.id).order_by(
        CompanionMemoryNote.created_at.desc(),
    ).limit(100).all()


@router.post("/memory/notes", status_code=201)
def create_memory_note(data: MemoryNoteInput, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    note = CompanionMemoryNote(user_id=current_user.id, content=data.content.strip())
    db.add(note)
    db.commit()
    db.refresh(note)
    return note


@router.put("/memory/notes/{note_id}")
def edit_memory_note(note_id: UUID, data: MemoryNoteInput, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    note = note_for_user(db, current_user, note_id)
    note.content = data.content.strip()
    db.commit()
    db.refresh(note)
    return note


@router.delete("/memory/notes/{note_id}", status_code=204)
def remove_memory_note(note_id: UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.delete(note_for_user(db, current_user, note_id))
    db.commit()
    return Response(status_code=204)


class MemorySearchInput(BaseModel):
    query: str = Field(min_length=1, max_length=400, pattern=r"\S")


@router.post("/memory/search")
def inspect_memory(data: MemorySearchInput, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    records = retrieve_memory(db, current_user, None, data.query)
    db.commit()
    return records


@router.get("/knowledge")
def search_public_knowledge(q: str = Query(min_length=1, max_length=400), topic: str | None = None, organisation: str | None = None, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return search_knowledge(db, q, topic=topic, organisation=organisation)


@router.post("/conversations", response_model=CompanionConversationResponse, status_code=status.HTTP_201_CREATED)
def create_conversation(
    data: CompanionConversationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return CompanionService.create_conversation(db, current_user.id, data)


@router.get("/conversations", response_model=list[CompanionConversationResponse])
def list_conversations(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return CompanionService.list_conversations(db, current_user.id)


@router.get("/conversations/{conversation_id}/messages", response_model=list[CompanionMessageResponse])
def get_messages(
    conversation_id: UUID,
    limit: int = Query(200, ge=1, le=200),
    before: UUID | None = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return CompanionService.get_messages(db, current_user.id, conversation_id, limit, before)


@router.post("/conversations/{conversation_id}/messages", response_model=CompanionSendResponse)
def send_message(
    conversation_id: UUID,
    data: CompanionMessageCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_message, assistant_message = CompanionService.send_message(db, current_user.id, conversation_id, data)
    return {"user_message": user_message, "assistant_message": assistant_message}


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    CompanionService.delete_conversation(db, current_user.id, conversation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
