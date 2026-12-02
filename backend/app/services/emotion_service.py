from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.emotion import EmotionEntry
from app.repositories.emotion_repository import EmotionRepository
from app.schemas.emotion import EmotionCreate


class EmotionService:
    @staticmethod
    def create_entry(db: Session, user_id: UUID, data: EmotionCreate) -> EmotionEntry:
        entry = EmotionEntry(user_id=user_id, label=data.label, intensity=data.intensity, note=data.note)
        return EmotionRepository.create(db, entry)

    @staticmethod
    def list_entries(db: Session, user_id: UUID, skip: int = 0, limit: int = 20):
        return EmotionRepository.get_user_entries(db, user_id, skip=skip, limit=limit)

    @staticmethod
    def get_entry(db: Session, user_id: UUID, emotion_id: UUID) -> EmotionEntry:
        entry = EmotionRepository.get_by_id(db, emotion_id)
        if not entry or entry.user_id != user_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Emotion entry not found")
        return entry

    @staticmethod
    def delete_entry(db: Session, user_id: UUID, emotion_id: UUID) -> None:
        entry = EmotionService.get_entry(db, user_id, emotion_id)
        EmotionRepository.delete(db, entry)
