from uuid import UUID

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database.dependencies import get_db
from app.models.user import User
from app.schemas.companion import (
    CompanionConversationCreate,
    CompanionConversationResponse,
    CompanionMessageCreate,
    CompanionMessageResponse,
    CompanionSendResponse,
)
from app.services.companion_service import CompanionService


router = APIRouter(prefix="/companion", tags=["Companion"])


@router.get("/status")
def companion_status(current_user: User = Depends(get_current_user)):
    return CompanionService.get_status()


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
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return CompanionService.get_messages(db, current_user.id, conversation_id)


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
