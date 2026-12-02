from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.sleep import SleepEntry
from app.repositories.sleep_repository import SleepRepository
from app.schemas.sleep import SleepCreate, SleepUpdate
from app.services.digital_twin_service import DigitalTwinService


class SleepService:
    @staticmethod
    def create_entry(db: Session, user_id: UUID, data: SleepCreate) -> SleepEntry:
        entry = SleepEntry(
            user_id=user_id,
            sleep_duration_hours=data.sleep_duration_hours,
            sleep_quality=data.sleep_quality,
            bedtime=data.bedtime,
            wake_time=data.wake_time,
            interruptions=data.interruptions,
            note=data.note,
        )
        created = SleepRepository.create(db, entry)
        DigitalTwinService.refresh_user_twin(db, user_id)
        return created

    @staticmethod
    def get_entry(db: Session, user_id: UUID, sleep_id: UUID) -> SleepEntry:
        entry = SleepRepository.get_by_id(db, sleep_id)
        if not entry or entry.user_id != user_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Sleep entry not found")
        return entry

    @staticmethod
    def list_entries(db: Session, user_id: UUID, skip: int = 0, limit: int = 20):
        return SleepRepository.get_user_entries(db, user_id, skip=skip, limit=limit)

    @staticmethod
    def update_entry(db: Session, user_id: UUID, sleep_id: UUID, data: SleepUpdate) -> SleepEntry:
        entry = SleepService.get_entry(db, user_id, sleep_id)
        update_data = data.model_dump(exclude_unset=True)
        updated = SleepRepository.update(db, entry, update_data)
        DigitalTwinService.refresh_user_twin(db, user_id)
        return updated

    @staticmethod
    def delete_entry(db: Session, user_id: UUID, sleep_id: UUID) -> None:
        entry = SleepService.get_entry(db, user_id, sleep_id)
        SleepRepository.delete(db, entry)
        DigitalTwinService.refresh_user_twin(db, user_id)

    @staticmethod
    def get_summary(db: Session, user_id: UUID, days: int = 30):
        return SleepRepository.get_summary(db, user_id, days=days)
