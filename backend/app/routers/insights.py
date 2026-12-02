from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database.dependencies import get_db
from app.models.user import User
from app.schemas.insight import InsightCreate, InsightResponse
from app.services.insight_service import InsightService

router = APIRouter(prefix="/insights", tags=["Insights"])


@router.post("", response_model=InsightResponse, status_code=status.HTTP_201_CREATED, summary="Create a user insight")
def create_insight(data: InsightCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return InsightService.create_insight(db, current_user.id, data)


@router.get("", response_model=list[InsightResponse], summary="List insights")
def list_insights(limit: int = Query(default=10, ge=1, le=50), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return InsightService.list_insights(db, current_user.id, limit=limit)
