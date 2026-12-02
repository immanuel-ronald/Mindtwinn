import re
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.models.goal import Goal
from app.repositories.goal_repository import GoalRepository
from app.schemas.goal import GoalCreate, GoalUpdate
from app.services.digital_twin_service import DigitalTwinService


def _safe_target_number(target_value: str | None) -> float | None:
    if not target_value:
        return None
    cleaned = str(target_value).strip()
    try:
        val = float(cleaned)
        return val if val > 0 else None
    except ValueError:
        match = re.search(r"(\d+(?:\.\d+)?)", cleaned)
        if match:
            val = float(match.group(1))
            return val if val > 0 else None
        return None


class GoalService:
    @staticmethod
    def create_goal(db: Session, user_id: UUID, data: GoalCreate) -> Goal:
        goal = Goal(
            user_id=user_id,
            title=data.title,
            description=data.description,
            target_value=data.target_value,
            current_value=data.current_value,
            target_type=data.target_type,
            start_date=data.start_date,
            end_date=data.end_date,
        )
        created = GoalRepository.create(db, goal)
        DigitalTwinService.refresh_user_twin(db, user_id)
        return created

    @staticmethod
    def get_goal(db: Session, user_id: UUID, goal_id: UUID) -> Goal:
        goal = GoalRepository.get_by_id(db, goal_id)
        if not goal or goal.user_id != user_id:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Goal not found")
        return goal

    @staticmethod
    def list_goals(db: Session, user_id: UUID, skip: int = 0, limit: int = 20):
        return GoalRepository.get_user_goals(db, user_id, skip=skip, limit=limit)

    @staticmethod
    def update_goal(db: Session, user_id: UUID, goal_id: UUID, data: GoalUpdate) -> Goal:
        goal = GoalService.get_goal(db, user_id, goal_id)
        update_data = data.model_dump(exclude_unset=True)
        updated = GoalRepository.update(db, goal, update_data)
        DigitalTwinService.refresh_user_twin(db, user_id)
        return updated

    @staticmethod
    def delete_goal(db: Session, user_id: UUID, goal_id: UUID) -> None:
        goal = GoalService.get_goal(db, user_id, goal_id)
        GoalRepository.delete(db, goal)
        DigitalTwinService.refresh_user_twin(db, user_id)

    @staticmethod
    def get_progress(db: Session, user_id: UUID):
        goals = GoalRepository.get_user_goals(db, user_id)
        result = []
        for goal in goals:
            if goal.is_completed:
                progress = 100.0
            else:
                target_num = _safe_target_number(goal.target_value)
                if target_num is None:
                    progress = 0.0
                else:
                    progress = min(100.0, (float(goal.current_value) / target_num) * 100.0)
            result.append({
                "goal_id": str(goal.id),
                "title": goal.title,
                "progress": round(progress, 2),
                "is_completed": goal.is_completed,
            })
        return result
