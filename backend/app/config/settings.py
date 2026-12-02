import os
import sys
from pathlib import Path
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

# Ensure relative sqlite URLs are made absolute against BACKEND_DIR so cwd differences never lose data
if DATABASE_URL.startswith("sqlite:///") and not DATABASE_URL.startswith("sqlite:////") and DATABASE_URL not in {"sqlite://", "sqlite:///:memory:"}:
    raw_path = DATABASE_URL.replace("sqlite:///", "")
    if raw_path.startswith("./"):
        raw_path = raw_path[2:]
    db_file_path = (BACKEND_DIR / raw_path).resolve()
    DATABASE_URL = f"sqlite:///{db_file_path.as_posix()}"
SECRET_KEY = os.getenv("SECRET_KEY", "super_secret_mindtwin_development_key_change_in_production")
if APP_ENV == "production" and SECRET_KEY == "super_secret_mindtwin_development_key_change_in_production":
    raise RuntimeError("SECRET_KEY must be configured in production")
ALGORITHM = os.getenv("ALGORITHM", "HS256")
ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "10080"))
REFRESH_TOKEN_EXPIRE_DAYS = int(os.getenv("REFRESH_TOKEN_EXPIRE_DAYS", "30"))
FRONTEND_BASE_URL = os.getenv("FRONTEND_BASE_URL", "http://localhost:5173").rstrip("/")
PASSWORD_RESET_EXPIRE_MINUTES = int(os.getenv("PASSWORD_RESET_EXPIRE_MINUTES", "30"))
SMTP_HOST = os.getenv("SMTP_HOST", "")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SMTP_FROM_EMAIL = os.getenv("SMTP_FROM_EMAIL", "")
SMTP_USE_SSL = os.getenv("SMTP_USE_SSL", "false").lower() == "true"
SMTP_STARTTLS = os.getenv("SMTP_STARTTLS", "true").lower() == "true"

CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv("CORS_ORIGINS", "http://localhost:3000,http://localhost:5173,http://127.0.0.1:3000,http://127.0.0.1:5173").split(",")
    if origin.strip()
]
AI_API_KEY = os.getenv("AI_API_KEY", "")
AI_PROVIDER = os.getenv("AI_PROVIDER", "openai-compatible")
AI_BASE_URL = os.getenv("AI_BASE_URL", "https://api.openai.com/v1/chat/completions")
AI_MODEL = os.getenv("AI_MODEL", "gpt-4o-mini")
