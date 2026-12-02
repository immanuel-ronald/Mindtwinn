from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.activity import ActivityEntry
from app.repositories.activity_repository import ActivityRepository
from app.schemas.activity import ActivityCreate, ActivityUpdate
from app.services.digital_twin_service import DigitalTwinService


class ActivityService:
    @staticmethod
    def create_entry(db: Session, user_id: UUID, data: ActivityCreate) -> ActivityEntry:
        entry = ActivityEntry(
            user_id=user_id,
            activity_type=data.activity_type.strip(),
            category=(data.category or "general").strip().lower(),
            duration_minutes=data.duration_minutes,
            intensity=data.intensity,
            occurred_at=data.occurred_at,
            note=data.note,
        )
        created = ActivityRepository.create(db, entry)
        DigitalTwinService.refresh_user_twin(db, user_id)
        return created

    @staticmethod
    def get_entry(db: Session, user_id: UUID, activity_id: UUID) -> ActivityEntry:
        entry = ActivityRepository.get_by_id(db, activity_id)
        if not entry or entry.user_id != user_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Activity entry not found")
        return entry

    @staticmethod
    def list_entries(db: Session, user_id: UUID, skip: int = 0, limit: int = 20):
        return ActivityRepository.get_user_entries(db, user_id, skip=skip, limit=limit)

    @staticmethod
    def update_entry(db: Session, user_id: UUID, activity_id: UUID, data: ActivityUpdate) -> ActivityEntry:
        entry = ActivityService.get_entry(db, user_id, activity_id)
        update_data = data.model_dump(exclude_unset=True)
        if "category" in update_data and update_data["category"]:
            update_data["category"] = update_data["category"].strip().lower()
        updated = ActivityRepository.update(db, entry, update_data)
        DigitalTwinService.refresh_user_twin(db, user_id)
        return updated

    @staticmethod
    def delete_entry(db: Session, user_id: UUID, activity_id: UUID) -> None:
        entry = ActivityService.get_entry(db, user_id, activity_id)
        ActivityRepository.delete(db, entry)
        DigitalTwinService.refresh_user_twin(db, user_id)

    @staticmethod
    def get_summary(db: Session, user_id: UUID, days: int = 30):
        return ActivityRepository.get_summary(db, user_id, days=days)
