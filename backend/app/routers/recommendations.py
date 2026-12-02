from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database.dependencies import get_db
from app.models.user import User
from app.schemas.recommendation import RecommendationCreate, RecommendationResponse
from app.services.recommendation_service import RecommendationService

router = APIRouter(prefix="/recommendations", tags=["Recommendations"])


@router.post("", response_model=RecommendationResponse, status_code=status.HTTP_201_CREATED, summary="Create a recommendation")
def create_recommendation(data: RecommendationCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return RecommendationService.create_recommendation(db, current_user.id, data)


@router.get("", response_model=list[RecommendationResponse], summary="List recommendations")
def list_recommendations(limit: int = Query(default=10, ge=1, le=50), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return RecommendationService.list_recommendations(db, current_user.id, limit=limit)
