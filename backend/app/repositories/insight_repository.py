from uuid import UUID

from sqlalchemy.orm import Session

from app.models.insight import Insight


class InsightRepository:
    @staticmethod
    def create(db: Session, insight: Insight) -> Insight:
        db.add(insight)
        db.commit()
        db.refresh(insight)
        return insight

    @staticmethod
    def get_user_insights(db: Session, user_id: UUID, limit: int = 10):
        return (
            db.query(Insight)
            .filter(Insight.user_id == user_id)
            .order_by(Insight.created_at.desc())
            .limit(limit)
            .all()
        )
