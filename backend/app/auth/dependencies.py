from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.auth.jwt_handler import decode_token
from app.database.dependencies import get_db
from app.models.intelligence import RevokedSession
from app.repositories.user_repository import UserRepository

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db)
):
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )

    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        raise credentials_exception

    email: str = payload.get("email") or payload.get("sub")
    if not email:
        raise credentials_exception

    user = UserRepository.get_by_email(db, email=email)
    if user is None:
        raise credentials_exception
    if payload.get("token_version", 0) != user.token_version:
        raise credentials_exception

    sid = payload.get("sid")
    if sid and db.get(RevokedSession, sid) is not None:
        raise credentials_exception
    return user
