from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.auth.dependencies import get_current_user
from app.database.dependencies import get_db
from app.models.emotion import EmotionEntry
from app.models.user import User
from app.schemas.emotion import EmotionCreate, EmotionResponse
from app.services.digital_twin_service import DigitalTwinService

router = APIRouter(prefix="/emotions", tags=["Emotions"])


@router.post("", response_model=EmotionResponse, status_code=status.HTTP_201_CREATED, summary="Record an emotion")
def create_emotion(data: EmotionCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    entry = EmotionEntry(user_id=current_user.id, label=data.label.strip().lower(), intensity=data.intensity, note=data.note)
    db.add(entry)
    db.commit()
    db.refresh(entry)
    DigitalTwinService.refresh_user_twin(db, current_user.id)
    return entry


@router.get("", response_model=list[EmotionResponse], summary="List recorded emotions")
def list_emotions(skip: int = Query(0, ge=0), limit: int = Query(20, ge=1, le=100), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return (
        db.query(EmotionEntry)
        .filter(EmotionEntry.user_id == current_user.id)
        .order_by(EmotionEntry.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )


@router.delete("/{emotion_id}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete an emotion entry")
def delete_emotion(emotion_id: UUID, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    entry = db.query(EmotionEntry).filter(EmotionEntry.id == emotion_id).first()
    if not entry or entry.user_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Emotion entry not found")
    db.delete(entry)
    db.commit()
    DigitalTwinService.refresh_user_twin(db, current_user.id)
    return None
