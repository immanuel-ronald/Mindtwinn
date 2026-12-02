from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database.dependencies import get_db
from app.models.user import User
from app.schemas.digital_twin import DigitalTwinResponse, DigitalTwinSnapshotResponse
from app.services.digital_twin_service import DigitalTwinService

router = APIRouter(prefix="/digital-twin", tags=["Digital Twin"])


@router.get("", response_model=DigitalTwinResponse, summary="Get current digital twin")
def get_digital_twin(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    twin = DigitalTwinService.refresh_user_twin(db, current_user.id)
    return twin


@router.get("/history", response_model=list[DigitalTwinSnapshotResponse], summary="Get digital twin history")
def get_history(limit: int = Query(default=20, ge=1, le=100), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return DigitalTwinService.get_snapshots(db, current_user.id, limit=limit)
