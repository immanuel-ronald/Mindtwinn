import hashlib
import logging
import secrets
import smtplib
import ssl
from datetime import datetime, timedelta, timezone
from email.message import EmailMessage

from sqlalchemy import update
from sqlalchemy.orm import Session

from app.config.settings import (
    APP_ENV,
    FRONTEND_BASE_URL,
    PASSWORD_RESET_EXPIRE_MINUTES,
    SMTP_FROM_EMAIL,
    SMTP_HOST,
    SMTP_PASSWORD,
    SMTP_PORT,
    SMTP_STARTTLS,
    SMTP_TIMEOUT_SECONDS,
    SMTP_USE_SSL,
    SMTP_USERNAME,
)
from app.models.password_reset import PasswordResetToken
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.utils.security import hash_password

logger = logging.getLogger(__name__)


def _token_digest(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _send_reset_email(email: str, link: str) -> None:
    if not SMTP_HOST or not SMTP_FROM_EMAIL:
        raise RuntimeError("Password reset email is not configured")
    message = EmailMessage()
    message["Subject"] = "Reset your MindTwinn password"
    message["From"] = SMTP_FROM_EMAIL
    message["To"] = email
    message.set_content(
        "A password reset was requested for your MindTwinn account.\n\n"
        f"Use this link within {PASSWORD_RESET_EXPIRE_MINUTES} minutes to choose a new password:\n{link}\n\n"
        "If you did not request this, you can ignore this email."
    )
    smtp_class = smtplib.SMTP_SSL if SMTP_USE_SSL else smtplib.SMTP
    smtp_options = {"timeout": SMTP_TIMEOUT_SECONDS}
    if SMTP_USE_SSL:
        smtp_options["context"] = ssl.create_default_context()
    with smtp_class(SMTP_HOST, SMTP_PORT, **smtp_options) as smtp:
        if SMTP_STARTTLS and not SMTP_USE_SSL:
            smtp.starttls(context=ssl.create_default_context())
        if SMTP_USERNAME:
            smtp.login(SMTP_USERNAME, SMTP_PASSWORD)
        smtp.send_message(message)


class PasswordResetService:
    @staticmethod
    def request_reset(db: Session, email: str) -> dict | None:
        normalized_email = str(email).strip().lower()
        user = UserRepository.get_by_email(db, normalized_email)
        if user is None:
            return None

        raw_token = secrets.token_urlsafe(32)
        reset_record = PasswordResetToken(
            user_id=user.id,
            token_hash=_token_digest(raw_token),
            expires_at=datetime.now(timezone.utc) + timedelta(minutes=PASSWORD_RESET_EXPIRE_MINUTES),
        )
        db.add(reset_record)
        db.commit()
        reset_link = f"{FRONTEND_BASE_URL}/#reset_token={raw_token}"
        email_sent = False
        try:
            _send_reset_email(user.email, reset_link)
            email_sent = True
            logger.info("Password reset email dispatched for user_id=%s", user.id)
        except Exception as exc:
            logger.warning("Password reset email delivery failed for user_id=%s (%s)", user.id, type(exc).__name__)
            if APP_ENV == "production":
                db.execute(
                    update(PasswordResetToken)
                    .where(PasswordResetToken.id == reset_record.id)
                    .values(consumed_at=datetime.now(timezone.utc))
                )
                db.commit()

        return {
            "token": raw_token,
            "link": reset_link,
            "email_sent": email_sent,
        }

    @staticmethod
    def confirm_reset(db: Session, token: str, new_password: str) -> bool:
        now = datetime.now(timezone.utc)
        digest = _token_digest(token)
        reset_record = db.query(PasswordResetToken).filter(PasswordResetToken.token_hash == digest).first()
        if reset_record is None:
            return False

        user = db.query(User).filter(User.id == reset_record.user_id).with_for_update().first()
        if user is None:
            return False

        consumed = db.execute(
            update(PasswordResetToken)
            .where(
                PasswordResetToken.id == reset_record.id,
                PasswordResetToken.user_id == user.id,
                PasswordResetToken.consumed_at.is_(None),
                PasswordResetToken.expires_at > now,
            )
            .values(consumed_at=now)
            .execution_options(synchronize_session=False)
        )
        if consumed.rowcount != 1:
            db.rollback()
            return False

        user.password_hash = hash_password(new_password)
        user.token_version += 1
        db.query(PasswordResetToken).filter(
            PasswordResetToken.user_id == user.id,
            PasswordResetToken.id != reset_record.id,
            PasswordResetToken.consumed_at.is_(None),
        ).update({PasswordResetToken.consumed_at: now}, synchronize_session=False)
        db.commit()
        return True
