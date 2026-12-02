from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from ai.sentiment import SentimentAnalyzer
from app.models.journal import JournalEntry
from app.repositories.journal_repository import JournalRepository
from app.schemas.journal import JournalCreate, JournalUpdate
from app.services.digital_twin_service import DigitalTwinService
from app.services.wellness_safety import WellnessSafety


class JournalService:

    @staticmethod
    def create_entry(
        db: Session,
        user_id: UUID,
        data: JournalCreate
    ) -> JournalEntry:
        safety = WellnessSafety.assess_text(data.content)
        if safety["requires_support"]:
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=safety["message"])
        entry = JournalEntry(
            user_id=user_id,
            title=data.title,
            content=data.content,
            mood_entry_id=data.mood_entry_id,
            tags=data.tags,
            is_private=data.is_private,
            sentiment_analysis=SentimentAnalyzer.analyze_text(data.content),
        )
        created = JournalRepository.create(db, entry)
        DigitalTwinService.refresh_user_twin(db, user_id)
        return created

    @staticmethod
    def get_entry(
        db: Session,
        user_id: UUID,
        journal_id: UUID
    ) -> JournalEntry:
        entry = JournalRepository.get_by_id(db, journal_id)
        if not entry or entry.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Journal entry not found"
            )
        return entry

    @staticmethod
    def list_entries(
        db: Session,
        user_id: UUID,
        skip: int = 0,
        limit: int = 20
    ) -> list[JournalEntry]:
        return JournalRepository.get_user_entries(
            db=db,
            user_id=user_id,
            skip=skip,
            limit=limit
        )

    @staticmethod
    def update_entry(
        db: Session,
        user_id: UUID,
        journal_id: UUID,
        data: JournalUpdate
    ) -> JournalEntry:
        entry = JournalService.get_entry(db, user_id, journal_id)
        update_data = data.model_dump(exclude_unset=True)
        if "content" in update_data and update_data["content"] is not None:
            safety = WellnessSafety.assess_text(update_data["content"])
            if safety["requires_support"]:
                raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail=safety["message"])
            update_data["sentiment_analysis"] = SentimentAnalyzer.analyze_text(update_data["content"])
        updated = JournalRepository.update(db, entry, update_data)
        DigitalTwinService.refresh_user_twin(db, user_id)
        return updated

    @staticmethod
    def delete_entry(
        db: Session,
        user_id: UUID,
        journal_id: UUID
    ) -> None:
        entry = JournalService.get_entry(db, user_id, journal_id)
        JournalRepository.delete(db, entry)
        DigitalTwinService.refresh_user_twin(db, user_id)

    @staticmethod
    def search_entries(
        db: Session,
        user_id: UUID,
        query: str | None = None,
        tag: str | None = None,
        skip: int = 0,
        limit: int = 20
    ) -> list[JournalEntry]:
        return JournalRepository.search(
            db=db,
            user_id=user_id,
            query=query,
            tag=tag,
            skip=skip,
            limit=limit
        )

    @staticmethod
    def get_recent_entries(
        db: Session,
        user_id: UUID,
        limit: int = 5
    ) -> list[JournalEntry]:
        return JournalRepository.recent_entries(
            db=db,
            user_id=user_id,
            limit=limit
        )
