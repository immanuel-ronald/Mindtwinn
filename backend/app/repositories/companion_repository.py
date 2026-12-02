from uuid import UUID

from sqlalchemy.orm import Session

from app.models.companion import CompanionConversation, CompanionMessage


class CompanionRepository:
    @staticmethod
    def get_conversation(db: Session, user_id: UUID, conversation_id: UUID) -> CompanionConversation | None:
        return (
            db.query(CompanionConversation)
            .filter(CompanionConversation.id == conversation_id, CompanionConversation.user_id == user_id)
            .first()
        )

    @staticmethod
    def list_conversations(db: Session, user_id: UUID) -> list[CompanionConversation]:
        return (
            db.query(CompanionConversation)
            .filter(CompanionConversation.user_id == user_id)
            .order_by(CompanionConversation.updated_at.desc())
            .all()
        )

    @staticmethod
    def list_messages(db: Session, user_id: UUID, conversation_id: UUID, limit: int = 200) -> list[CompanionMessage]:
        return (
            db.query(CompanionMessage)
            .filter(CompanionMessage.user_id == user_id, CompanionMessage.conversation_id == conversation_id)
            .order_by(CompanionMessage.created_at.asc(), CompanionMessage.id.asc())
            .limit(limit)
            .all()
        )