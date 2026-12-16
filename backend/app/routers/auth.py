import time
from collections import defaultdict, deque

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy.orm import Session

from app.config.settings import APP_ENV
from app.auth.dependencies import get_current_user, oauth2_scheme
from app.database.dependencies import get_db
from app.models.user import User
from app.schemas.password_reset import PasswordResetConfirm, PasswordResetRequest
from app.schemas.token import RefreshTokenRequest, Token
from app.schemas.user import ChangePasswordRequest, UserCreate, UserLogin, UserResponse
from app.services.auth_service import AuthService
from app.services.password_reset_service import PasswordResetService

router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)
_reset_requests = defaultdict(deque)
_reset_confirmations = defaultdict(deque)


def _check_reset_rate_limit(request: Request, bucket: dict, limit: int, window: int) -> None:
    now = time.monotonic()
    key = request.client.host if request.client else "unknown"
    attempts = bucket[key]
    while attempts and now - attempts[0] >= window:
        attempts.popleft()
    if len(attempts) >= limit:
        raise HTTPException(status_code=429, detail="Too many password reset attempts. Please try again later.")
    attempts.append(now)


@router.post("/password-reset/request")
def request_password_reset(
    body: PasswordResetRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    _check_reset_rate_limit(request, _reset_requests, limit=5, window=3600)
    reset_info = PasswordResetService.request_reset(db, str(body.email))
    response = {
        "message": "If an account exists for that email, a password reset link has been sent."
    }
    if reset_info and APP_ENV == "development" and not reset_info.get("email_sent"):
        response["dev_reset_token"] = reset_info["token"]
        response["dev_reset_url"] = reset_info["link"]
        response["message"] = (
            "Password reset token generated. In development mode (or when SMTP is unconfigured), "
            "you can complete password reset directly."
        )
    return response


@router.post("/password-reset/confirm")
def confirm_password_reset(
    body: PasswordResetConfirm,
    request: Request,
    db: Session = Depends(get_db),
):
    _check_reset_rate_limit(request, _reset_confirmations, limit=10, window=900)
    if not PasswordResetService.confirm_reset(db, body.token, body.new_password):
        raise HTTPException(status_code=400, detail="This reset link is invalid or has expired. Request a new one.")
    return {"message": "Your password has been reset. Please sign in with your new password."}


@router.post("/signup", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def signup(user: UserCreate, db: Session = Depends(get_db)):
    try:
        return AuthService.register_user(db, user)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/login", response_model=Token)
def login(
    login_data: UserLogin,
    db: Session = Depends(get_db)
):
    try:
        return AuthService.login_user(
            db,
            login_data
        )
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )


@router.post("/refresh", response_model=Token)
def refresh_token(
    body: RefreshTokenRequest,
    db: Session = Depends(get_db)
):
    try:
        return AuthService.refresh_access_token(db, body.refresh_token)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e)
        )


@router.post("/logout", status_code=204)
def logout(token: str = Depends(oauth2_scheme), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    AuthService.revoke_session(db, current_user, token)
    return Response(status_code=204)


@router.post("/change-password", response_model=Token)
def change_password(
    body: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    try:
        return AuthService.change_password(db, current_user, body.current_password, body.new_password)
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
