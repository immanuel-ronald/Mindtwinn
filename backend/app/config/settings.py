import os
import sys
from pathlib import Path
from urllib.parse import urlsplit

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[2]
ROOT_DIR = BACKEND_DIR.parent

# Load environment variables explicitly from backend or project root
if (BACKEND_DIR / ".env").exists():
    load_dotenv(BACKEND_DIR / ".env")
elif (ROOT_DIR / ".env").exists():
    load_dotenv(ROOT_DIR / ".env")
else:
    load_dotenv()

is_pytest_invocation = any("pytest" in arg for arg in sys.argv)
APP_ENV = os.getenv("APP_ENV")

if not APP_ENV and is_pytest_invocation:
    os.environ["APP_ENV"] = "test"
    APP_ENV = "test"

if not APP_ENV:
    APP_ENV = "development"

is_test_runtime = APP_ENV == "test" or "pytest" in sys.modules or os.getenv("PYTEST_CURRENT_TEST") is not None

if is_test_runtime:
    default_db = f"sqlite:///{(BACKEND_DIR / 'test_mindtwin.db').resolve().as_posix()}"
    DATABASE_URL = os.getenv("DATABASE_URL", default_db)
else:
    default_db = f"sqlite:///{(BACKEND_DIR / 'mindtwin_local.db').resolve().as_posix()}"
    DATABASE_URL = os.getenv("DATABASE_URL", default_db)

if DATABASE_URL.startswith("postgres://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql://", 1)

# Ensure relative sqlite URLs are made absolute against BACKEND_DIR so cwd differences never lose data
if DATABASE_URL.startswith("sqlite:///") and not DATABASE_URL.startswith("sqlite:////") and DATABASE_URL not in {"sqlite://", "sqlite:///:memory:"}:
    raw_path = DATABASE_URL.replace("sqlite:///", "")
    if raw_path.startswith("./"):
        raw_path = raw_path[2:]
    db_file_path = (BACKEND_DIR / raw_path).resolve()
    DATABASE_URL = f"sqlite:///{db_file_path.as_posix()}"
SECRET_KEY = os.getenv("SECRET_KEY", "super_secret_mindtwin_development_key_change_in_production")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "10080"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "30"))
FRONTEND_BASE_URL = os.getenv("FRONTEND_BASE_URL", "http://localhost:5187").rstrip("/")
PASSWORD_RESET_EXPIRE_MINUTES = int(os.getenv("PASSWORD_RESET_EXPIRE_MINUTES", "30"))
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM_EMAIL = os.getenv("SMTP_FROM_EMAIL", "")
SMTP_USE_SSL = os.getenv("SMTP_USE_SSL", "false").lower() == "true"
SMTP_STARTTLS = os.getenv("SMTP_STARTTLS", "false" if SMTP_USE_SSL else "true").lower() == "true"
SMTP_TIMEOUT_SECONDS = int(os.getenv("SMTP_TIMEOUT_SECONDS", "15"))

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:5187,http://127.0.0.1:3000,http://127.0.0.1:5187").split(",")
    if origin.strip()
]
AI_API_KEY = os.getenv("AI_API_KEY", "")
AI_PROVIDER = os.getenv("AI_PROVIDER", "openai-compatible")
AI_BASE_URL = os.getenv("AI_BASE_URL", "https://api.openai.com/v1/chat/completions")
AI_MODEL = os.getenv("AI_MODEL", "gpt-4o-mini")


def _is_https_origin(value: str) -> bool:
    parsed = urlsplit(value)
    return (
        parsed.scheme == "https"
        and bool(parsed.netloc)
        and parsed.path in {"", "/"}
        and not parsed.query
        and not parsed.fragment
    )


def _validate_production_settings() -> None:
    if SECRET_KEY == "super_secret_mindtwin_development_key_change_in_production":
        raise RuntimeError("SECRET_KEY must be configured in production")
    if not DATABASE_URL.startswith(("postgresql://", "postgresql+psycopg2://")):
        raise RuntimeError("DATABASE_URL must use PostgreSQL in production")
    if not _is_https_origin(FRONTEND_BASE_URL):
        raise RuntimeError("FRONTEND_BASE_URL must be an HTTPS origin in production")
    if not SMTP_HOST or not SMTP_FROM_EMAIL:
        raise RuntimeError("SMTP_HOST and SMTP_FROM_EMAIL must be configured in production")
    if bool(SMTP_USERNAME) != bool(SMTP_PASSWORD):
        raise RuntimeError("SMTP_USERNAME and SMTP_PASSWORD must be configured together")
    if SMTP_USE_SSL and SMTP_STARTTLS:
        raise RuntimeError("Configure only one SMTP transport: implicit SSL or STARTTLS")
    if not SMTP_USE_SSL and not SMTP_STARTTLS:
        raise RuntimeError("SMTP must use SSL or STARTTLS in production")
    if not 1 <= SMTP_PORT <= 65535:
        raise RuntimeError("SMTP_PORT must be between 1 and 65535")
    if SMTP_TIMEOUT_SECONDS <= 0:
        raise RuntimeError("SMTP_TIMEOUT_SECONDS must be greater than zero")
    if not CORS_ORIGINS or any(not _is_https_origin(origin) for origin in CORS_ORIGINS):
        raise RuntimeError("CORS_ORIGINS must contain HTTPS origins in production")


if APP_ENV == "production":
    _validate_production_settings()
