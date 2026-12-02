from sqlalchemy.orm import Session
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

        payload = {"sub": str(user.id), "email": user.email, "token_version": user.token_version}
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

        token_data = {"sub": str(user.id), "email": user.email, "token_version": user.token_version}
        new_access_token = create_access_token(token_data)
        new_refresh_token = create_refresh_token(token_data)

        return {
            "access_token": new_access_token,
            "token_type": "bearer",
            "refresh_token": new_refresh_token,
        }

    @staticmethod
    def change_password(db: Session, user: User, current_password: str, new_password: str) -> dict:
        if not verify_password(current_password, user.password_hash):
            raise ValueError("Current password is incorrect")
        user.password_hash = hash_password(new_password)
        user.token_version += 1
        db.commit()
        db.refresh(user)
        payload = {"sub": str(user.id), "email": user.email, "token_version": user.token_version}
        return {
            "access_token": create_access_token(payload),
            "token_type": "bearer",
            "refresh_token": create_refresh_token(payload),
        }
