from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.mood import MoodEntry
from app.repositories.mood_repository import MoodRepository
from app.schemas.mood import MoodCreate, MoodUpdate
from app.services.digital_twin_service import DigitalTwinService


class MoodService:

    @staticmethod
    def create_entry(
        db: Session,
        user_id: UUID,
        data: MoodCreate
    ) -> MoodEntry:
        entry = MoodEntry(
            user_id=user_id,
            mood_score=data.mood_score,
            energy_level=data.energy_level,
            stress_level=data.stress_level,
            note=data.note,
            tags=data.tags
        )
        created = MoodRepository.create(db, entry)
        DigitalTwinService.refresh_user_twin(db, user_id)
        return created

    @staticmethod
    def get_entry(
        db: Session,
        user_id: UUID,
        mood_id: UUID
    ) -> MoodEntry:
        entry = MoodRepository.get_by_id(db, mood_id)
        if not entry or entry.user_id != user_id:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Mood entry not found"
            )
        return entry

    @staticmethod
    def list_entries(
        db: Session,
        user_id: UUID,
        skip: int = 0,
        limit: int = 20
    ) -> list[MoodEntry]:
        return MoodRepository.get_user_entries(
            db=db,
            user_id=user_id,
            skip=skip,
            limit=limit
        )

    @staticmethod
    def update_entry(
        db: Session,
        user_id: UUID,
        mood_id: UUID,
        data: MoodUpdate
    ) -> MoodEntry:
        entry = MoodService.get_entry(db, user_id, mood_id)
        update_data = data.model_dump(exclude_unset=True)
        updated = MoodRepository.update(db, entry, update_data)
        DigitalTwinService.refresh_user_twin(db, user_id)
        return updated

    @staticmethod
    def delete_entry(
        db: Session,
        user_id: UUID,
        mood_id: UUID
    ) -> None:
        entry = MoodService.get_entry(db, user_id, mood_id)
        MoodRepository.delete(db, entry)
        DigitalTwinService.refresh_user_twin(db, user_id)

    @staticmethod
    def get_stats(
        db: Session,
        user_id: UUID,
        days: int = 30
    ) -> dict:
        return MoodRepository.get_user_stats(db, user_id, days)
