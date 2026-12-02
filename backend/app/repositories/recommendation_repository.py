from uuid import UUID

from sqlalchemy.orm import Session

from app.models.recommendation import Recommendation


class RecommendationRepository:
    @staticmethod
    def create(db: Session, recommendation: Recommendation) -> Recommendation:
        db.add(recommendation)
        db.commit()
        db.refresh(recommendation)
        return recommendation

    @staticmethod
    def get_user_recommendations(db: Session, user_id: UUID, limit: int = 10):
        return (
            db.query(Recommendation)
            .filter(Recommendation.user_id == user_id)
            .order_by(Recommendation.created_at.desc())
            .limit(limit)
            .all()
        )
