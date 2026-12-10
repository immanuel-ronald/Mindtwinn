from datetime import datetime, timezone
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database.dependencies import get_db
from app.models.user import User
from app.schemas.companion import (
    CompanionConversationCreate,
    CompanionConversationResponse,
    CompanionMemorySettings,
    CompanionMessageCreate,
    CompanionMessageResponse,
    CompanionSendResponse,
)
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
    db.commit()
    return {"enabled": data.enabled}


@router.delete("/memory", status_code=status.HTTP_204_NO_CONTENT)
def clear_memory(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    current_user.ai_memory_enabled = False
    current_user.ai_memory_cleared_at = datetime.now(timezone.utc)
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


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
