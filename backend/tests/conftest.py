import os
import sys

# Ensure backend and root project directories are on Python path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "../..")))

os.environ.setdefault("APP_ENV", "test")
os.environ["DATABASE_URL"] = "sqlite:///./test_mindtwin.db"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database.base import Base
from app.database.dependencies import get_db
from app.main import app

# Keep tests isolated from any existing local SQLite files.
SQLALCHEMY_TEST_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_TEST_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


@pytest.fixture(scope="session", autouse=True)
def setup_test_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def db_session():
    connection = engine.connect()
    transaction = connection.begin()
    session = TestingSessionLocal(bind=connection)

    yield session

    session.close()
    if transaction.is_active:
        transaction.rollback()
    connection.close()


@pytest.fixture
def client(db_session):
    def _get_test_db():
        try:
            yield db_session
        finally:
            pass

    app.dependency_overrides[get_db] = _get_test_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def auth_user_a(client):
    user_data = {
        "full_name": "Test User A",
        "email": "user_a@example.com",
        "password": "Password123!"
    }
    client.post("/auth/signup", json=user_data)
    login_res = client.post("/auth/login", json={"email": user_data["email"], "password": user_data["password"]})
    token_info = login_res.json()
    return {
        "user_data": user_data,
        "tokens": token_info,
        "headers": {"Authorization": f"Bearer {token_info['access_token']}"}
    }


@pytest.fixture
def auth_user_b(client):
    user_data = {
        "full_name": "Test User B",
        "email": "user_b@example.com",
        "password": "Password123!"
    }
    client.post("/auth/signup", json=user_data)
    login_res = client.post("/auth/login", json={"email": user_data["email"], "password": user_data["password"]})
    token_info = login_res.json()
    return {
        "user_data": user_data,
        "tokens": token_info,
        "headers": {"Authorization": f"Bearer {token_info['access_token']}"}
    }
