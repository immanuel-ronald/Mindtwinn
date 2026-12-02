import logging
import os
import sys
import time
from collections import defaultdict, deque

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))

from fastapi import Depends, FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.config.settings import APP_ENV, CORS_ORIGINS
from app.database.dependencies import get_db
from app.routers.activities import router as activities_router
from app.routers.analytics import router as analytics_router
from app.routers.auth import router as auth_router
from app.routers.companion import router as companion_router
from app.routers.dashboard import router as dashboard_router
from app.routers.digital_twin import router as digital_twin_router
from app.routers.emotions import router as emotions_router
from app.routers.goals import router as goals_router
from app.routers.habits import router as habits_router
from app.routers.insights import router as insights_router
from app.routers.journal import router as journal_router
from app.routers.mood import router as mood_router
from app.routers.recommendations import router as recommendations_router
from app.routers.sleep import router as sleep_router
from app.routers.users import router as users_router

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)

app = FastAPI(
    title="MindTwin API",
    description="Production Behavioral Data & Digital Twin API Backend",
    version="1.1.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

logger = logging.getLogger("mindtwin.api")
_auth_requests = defaultdict(deque)
_RATE_WINDOW_SECONDS = 60
_RATE_LIMIT = 30


@app.middleware("http")
async def request_logging_and_auth_rate_limit(request: Request, call_next):
    started = time.perf_counter()
    client_ip = request.client.host if request.client else "unknown"
    if APP_ENV != "test" and request.url.path.startswith("/auth/"):
        now = time.monotonic()
        requests = _auth_requests[client_ip]
        while requests and now - requests[0] > _RATE_WINDOW_SECONDS:
            requests.popleft()
        if len(requests) >= _RATE_LIMIT:
            logger.warning("auth rate limit exceeded path=%s client=%s", request.url.path, client_ip)
            return JSONResponse(status_code=429, content={"detail": "Too many authentication requests"})
        requests.append(now)
    response = await call_next(request)
    duration_ms = round((time.perf_counter() - started) * 1000, 2)
    logger.info("request method=%s path=%s status=%s duration_ms=%s", request.method, request.url.path, response.status_code, duration_ms)
    return response


# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API Routers
app.include_router(auth_router)
app.include_router(companion_router)
app.include_router(users_router)
app.include_router(journal_router)
app.include_router(mood_router)
app.include_router(activities_router)
app.include_router(habits_router)
app.include_router(sleep_router)
app.include_router(goals_router)
app.include_router(digital_twin_router)
app.include_router(emotions_router)
app.include_router(insights_router)
app.include_router(recommendations_router)
app.include_router(dashboard_router)
app.include_router(analytics_router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.exception("Unhandled error on path=%s", request.url.path)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An internal server error occurred."},
    )


@app.get("/")
def home():
    return {"message": "MindTwin Backend & Digital Twin API Running"}


@app.get("/health", tags=["System"])
def health_check(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "healthy", "database": "connected"}
    except Exception:
        return JSONResponse(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            content={"status": "unhealthy", "database": "unavailable"},
        )
