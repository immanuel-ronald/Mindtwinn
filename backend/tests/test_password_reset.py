from datetime import datetime, timedelta, timezone

import pytest

from app.models.password_reset import PasswordResetToken
from app.models.user import User
from app.services.password_reset_service import _token_digest
from app.utils.security import verify_password
import app.config.settings as app_settings
import app.services.password_reset_service as reset_service
import app.routers.auth as auth_router


def _request_reset(client, email):
    return client.post("/auth/password-reset/request", json={"email": email})


def test_password_reset_changes_password_consumes_token_and_revokes_sessions(client, auth_user_a, db_session, monkeypatch):
    issued = []
    monkeypatch.setattr(reset_service, "_send_reset_email", lambda email, link: issued.append(link))
    assert client.post("/journal", headers=auth_user_a["headers"], json={
        "content": "Preserve this synthetic reflection after a password reset.",
    }).status_code == 201
    auth_router._reset_requests.clear()
    response = _request_reset(client, auth_user_a["user_data"]["email"])
    assert response.status_code == 200
    assert response.json()["message"] == "If an account exists for that email, a password reset link has been sent."
    assert _request_reset(client, auth_user_a["user_data"]["email"]).status_code == 200

    token = issued[-1].split("reset_token=", 1)[1]
    other_token = issued[0].split("reset_token=", 1)[1]
    records = db_session.query(PasswordResetToken).all()
    assert {record.token_hash for record in records} == {_token_digest(token), _token_digest(other_token)}
    assert all(token not in record.token_hash and other_token not in record.token_hash for record in records)

    result = client.post("/auth/password-reset/confirm", json={"token": token, "new_password": "BetterPassword456!"})
    assert result.status_code == 200
    user = db_session.query(User).filter_by(email=auth_user_a["user_data"]["email"]).one()
    assert verify_password("BetterPassword456!", user.password_hash)
    assert all(record.consumed_at is not None for record in records)
    assert client.get("/users/me", headers=auth_user_a["headers"]).status_code == 401
    assert client.post("/auth/refresh", json={"refresh_token": auth_user_a["tokens"]["refresh_token"]}).status_code == 401
    login = client.post("/auth/login", json={"email": user.email, "password": "BetterPassword456!"})
    assert login.status_code == 200
    journal = client.get("/journal", headers={"Authorization": f"Bearer {login.json()['access_token']}"})
    assert journal.json()[0]["content"] == "Preserve this synthetic reflection after a password reset."
    assert client.post("/auth/password-reset/confirm", json={"token": token, "new_password": "OtherPassword789!"}).status_code == 400
    assert client.post("/auth/password-reset/confirm", json={"token": other_token, "new_password": "OtherPassword789!"}).status_code == 400


def test_invalid_and_expired_reset_tokens(client, auth_user_a, db_session, monkeypatch):
    issued = {}
    monkeypatch.setattr(reset_service, "_send_reset_email", lambda email, link: issued.update(link=link))
    auth_router._reset_requests.clear()
    assert _request_reset(client, auth_user_a["user_data"]["email"]).status_code == 200
    token = issued["link"].split("reset_token=", 1)[1]
    record = db_session.query(PasswordResetToken).one()
    record.expires_at = datetime.now(timezone.utc) - timedelta(minutes=1)
    db_session.flush()

    invalid = client.post("/auth/password-reset/confirm", json={"token": "x" * 43, "new_password": "BetterPassword456!"})
    expired = client.post("/auth/password-reset/confirm", json={"token": token, "new_password": "BetterPassword456!"})
    assert invalid.status_code == expired.status_code == 400
    assert invalid.json() == expired.json()


def test_unknown_email_and_email_failure_use_generic_response(client, auth_user_a, monkeypatch):
    auth_router._reset_requests.clear()
    monkeypatch.setattr(reset_service, "_send_reset_email", lambda email, link: (_ for _ in ()).throw(RuntimeError("smtp unavailable")))
    known = _request_reset(client, auth_user_a["user_data"]["email"])
    auth_router._reset_requests.clear()
    unknown = _request_reset(client, "nobody@example.com")
    assert known.status_code == unknown.status_code == 200
    assert known.json() == unknown.json()


def test_password_reset_request_and_confirmation_rate_limits(client):
    auth_router._reset_requests.clear()
    auth_router._reset_confirmations.clear()
    for _ in range(5):
        assert _request_reset(client, "nobody@example.com").status_code == 200
    assert _request_reset(client, "nobody@example.com").status_code == 429

    for _ in range(10):
        assert client.post("/auth/password-reset/confirm", json={"token": "z" * 43, "new_password": "BetterPassword456!"}).status_code == 400
    assert client.post("/auth/password-reset/confirm", json={"token": "z" * 43, "new_password": "BetterPassword456!"}).status_code == 429


@pytest.mark.parametrize(
    ("use_ssl", "starttls", "smtp_attribute"),
    [
        (False, True, "SMTP"),
        (True, False, "SMTP_SSL"),
    ],
)
def test_reset_email_uses_configured_tls_transport(
    monkeypatch, use_ssl, starttls, smtp_attribute
):
    class FakeSMTP:
        def __init__(self, host, port, **kwargs):
            self.host = host
            self.port = port
            self.options = kwargs
            self.calls = []

        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def starttls(self, **kwargs):
            self.calls.append(("starttls", kwargs))

        def login(self, username, password):
            self.calls.append(("login", username, password))

        def send_message(self, message):
            self.calls.append(("send_message", message))

    client = FakeSMTP("smtp.example.com", 587)

    def smtp_factory(host, port, **kwargs):
        client.host = host
        client.port = port
        client.options = kwargs
        return client

    monkeypatch.setattr(reset_service.smtplib, smtp_attribute, smtp_factory)
    monkeypatch.setattr(reset_service, "SMTP_HOST", "smtp.example.com")
    monkeypatch.setattr(reset_service, "SMTP_PORT", 587)
    monkeypatch.setattr(reset_service, "SMTP_FROM_EMAIL", "noreply@example.com")
    monkeypatch.setattr(reset_service, "SMTP_USERNAME", "mailer")
    monkeypatch.setattr(reset_service, "SMTP_PASSWORD", "secret")
    monkeypatch.setattr(reset_service, "SMTP_TIMEOUT_SECONDS", 23)
    monkeypatch.setattr(reset_service, "SMTP_USE_SSL", use_ssl)
    monkeypatch.setattr(reset_service, "SMTP_STARTTLS", starttls)

    reset_service._send_reset_email("user@example.com", "https://app.example.com/reset")

    assert client.options["timeout"] == 23
    assert any(call[0] == "send_message" for call in client.calls)
    assert any(call[0] == "login" for call in client.calls)
    assert any(call[0] == "starttls" for call in client.calls) is (not use_ssl)
    if use_ssl:
        assert "context" in client.options
    else:
        assert "context" in next(call[1] for call in client.calls if call[0] == "starttls")


def test_production_settings_reject_missing_smtp_configuration(monkeypatch):
    monkeypatch.setattr(app_settings, "SECRET_KEY", "configured-secret")
    monkeypatch.setattr(app_settings, "DATABASE_URL", "postgresql+psycopg2://user:pass@db/mindtwin")
    monkeypatch.setattr(app_settings, "FRONTEND_BASE_URL", "https://app.example.com")
    monkeypatch.setattr(app_settings, "SMTP_HOST", "")

    with pytest.raises(RuntimeError, match="SMTP_HOST and SMTP_FROM_EMAIL"):
        app_settings._validate_production_settings()
