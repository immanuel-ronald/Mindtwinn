from datetime import datetime
from uuid import UUID

from sqlalchemy import and_, or_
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
    def list_messages(
        db: Session, user_id: UUID, conversation_id: UUID, limit: int = 200, before: UUID | None = None, *, after: datetime | None = None,
    ) -> list[CompanionMessage] | None:
        query = db.query(CompanionMessage).filter(
            CompanionMessage.user_id == user_id, CompanionMessage.conversation_id == conversation_id,
        )
        if before is not None:
            cursor = query.filter(CompanionMessage.id == before).first()
            if cursor is None:
                return None
            query = query.filter(or_(
                CompanionMessage.created_at < cursor.created_at,
                and_(CompanionMessage.created_at == cursor.created_at, CompanionMessage.id < cursor.id),
            ))
        if after is not None:
            query = query.filter(CompanionMessage.created_at > after)
        rows = query.order_by(CompanionMessage.created_at.desc(), CompanionMessage.id.desc()).limit(limit).all()
        return list(reversed(rows))
