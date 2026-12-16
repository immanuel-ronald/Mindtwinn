from uuid import UUID

from sqlalchemy.orm import Session

from app.models.goal import Goal, GoalProgressEntry


class GoalRepository:
    @staticmethod
    def _record_progress(db: Session, goal: Goal) -> None:
        db.add(GoalProgressEntry(goal_id=goal.id, current_value=goal.current_value,
                                 target_value=goal.target_value, is_completed=goal.is_completed))

    @staticmethod
    def create(db: Session, goal: Goal) -> Goal:
        db.add(goal)
        db.flush()
        GoalRepository._record_progress(db, goal)
        db.commit()
        db.refresh(goal)
        return goal

    @staticmethod
    def get_by_id(db: Session, goal_id: UUID) -> Goal | None:
        return db.query(Goal).filter(Goal.id == goal_id).first()

    @staticmethod
    def get_user_goals(db: Session, user_id: UUID, skip: int = 0, limit: int = 20):
        return (
            db.query(Goal)
            .filter(Goal.user_id == user_id)
            .order_by(Goal.created_at.desc())
            .offset(skip)
            .limit(limit)
            .all()
        )

    @staticmethod
    def update(db: Session, goal: Goal, update_data: dict) -> Goal:
        original = goal.current_value, goal.target_value, goal.is_completed
        for key, value in update_data.items():
            if value is not None:
                setattr(goal, key, value)
        if original != (goal.current_value, goal.target_value, goal.is_completed):
            GoalRepository._record_progress(db, goal)
        db.commit()
        db.refresh(goal)
        return goal

    @staticmethod
    def delete(db: Session, goal: Goal) -> None:
        db.delete(goal)
        db.commit()
