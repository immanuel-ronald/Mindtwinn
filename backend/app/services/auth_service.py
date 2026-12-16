from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy import update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.config.settings import ACCESS_TOKEN_EXPIRE_MINUTES, REFRESH_TOKEN_EXPIRE_DAYS
from app.models.intelligence import RevokedSession
from app.models.user import User
from app.schemas.user import UserCreate, UserLogin
from app.repositories.user_repository import UserRepository
from app.utils.security import hash_password, verify_password
from app.auth.jwt_handler import create_access_token, create_refresh_token, decode_token


class AuthService:

    @staticmethod
    def register_user(db: Session, user_data: UserCreate):
        normalized_email = str(user_data.email).strip().lower()
        existing_user = UserRepository.get_by_email(db, normalized_email)

        if existing_user:
            raise ValueError("Email already registered")

        user = User(
            full_name=user_data.full_name.strip(),
            email=normalized_email,
            password_hash=hash_password(user_data.password),
        )

        return UserRepository.create(db, user)

    @staticmethod
    def login_user(db: Session, login_data: UserLogin):
        normalized_email = str(login_data.email).strip().lower()
        user = UserRepository.get_by_email(db, normalized_email)

        if not user:
            raise ValueError("Invalid email or password")

        if not verify_password(login_data.password, user.password_hash):
            raise ValueError("Invalid email or password")

        payload = {"sub": str(user.id), "email": user.email, "token_version": user.token_version, "sid": str(uuid4())}
        access_token = create_access_token(payload)
        refresh_token = create_refresh_token(payload)

        return {
            "access_token": access_token,
            "token_type": "bearer",
            "refresh_token": refresh_token,
        }

    @staticmethod
    def refresh_access_token(db: Session, refresh_token: str):
        payload = decode_token(refresh_token)
        if not payload or payload.get("type") != "refresh":
            raise ValueError("Invalid or expired refresh token")

        email = (payload.get("email") or payload.get("sub") or "").strip().lower()
        user = UserRepository.get_by_email(db, email)
        if not user or payload.get("token_version", 0) != user.token_version:
            raise ValueError("User not found")

        sid = payload.get("sid")
        if sid and db.get(RevokedSession, sid) is not None:
            raise ValueError("Session revoked")
        token_data = {"sub": str(user.id), "email": user.email, "token_version": user.token_version}
        if sid:
            token_data["sid"] = sid
        new_access_token = create_access_token(token_data)
        new_refresh_token = create_refresh_token(token_data)

        return {
            "access_token": new_access_token,
            "token_type": "bearer",
            "refresh_token": new_refresh_token,
        }

    @staticmethod
    def revoke_session(db: Session, user: User, token: str):
        sid = (decode_token(token) or {}).get("sid")
        if not sid:
            # Older clients shared one token version and have no individual session identifier.
            db.execute(update(User).where(User.id == user.id).values(token_version=User.token_version + 1))
        else:
            now = datetime.now(timezone.utc)
            lifetime = max(timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES), timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS))
            db.query(RevokedSession).filter(RevokedSession.expires_at < now).delete()
            try:
                with db.begin_nested():
                    db.add(RevokedSession(id=sid, user_id=user.id, expires_at=now + lifetime + timedelta(minutes=1)))
                    db.flush()
            except IntegrityError:
                if db.get(RevokedSession, sid) is None:
                    raise
        db.commit()

    @staticmethod
    def change_password(db: Session, user: User, current_password: str, new_password: str) -> dict:
        if not verify_password(current_password, user.password_hash):
            raise ValueError("Current password is incorrect")
        user.password_hash = hash_password(new_password)
        user.token_version += 1
        db.commit()
        db.refresh(user)
        payload = {"sub": str(user.id), "email": user.email, "token_version": user.token_version, "sid": str(uuid4())}
        return {
            "access_token": create_access_token(payload),
            "token_type": "bearer",
            "refresh_token": create_refresh_token(payload),
        }
