from uuid import UUID

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database.base import Base
from app.database.dependencies import get_db
from app.main import app
from app.models.companion import CompanionConversation, CompanionMessage
from app.models.mood import MoodEntry
from app.services import companion_service


class PersistedReplyProvider:
    def generate_reply(self, messages):
        return "A persisted assistant reply."


def test_api_record_survives_database_reopen(tmp_path):
    database_url = f"sqlite:///{tmp_path / 'persistent-check.db'}"
    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(autoflush=False, autocommit=False, bind=engine)

    def get_test_db():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = get_test_db
    try:
        with TestClient(app) as client:
            signup = client.post(
                "/auth/signup",
                json={"full_name": "Persistence Test", "email": "persist@example.com", "password": "Password123!"},
            )
            assert signup.status_code == 201
            login = client.post(
                "/auth/login",
                json={"email": "persist@example.com", "password": "Password123!"},
            )
            assert login.status_code == 200
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
            created = client.post("/mood", headers=headers, json={"mood_score": 8})
            assert created.status_code == 201
            record_id = created.json()["id"]
            listed = client.get("/mood", headers=headers)
            assert listed.status_code == 200
            assert any(entry["id"] == record_id for entry in listed.json())
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()

    reopened_engine = create_engine(database_url, connect_args={"check_same_thread": False})
    try:
        with sessionmaker(bind=reopened_engine)() as session:
            persisted = session.query(MoodEntry).filter(MoodEntry.id == UUID(record_id)).one()
            assert persisted.mood_score == 8
    finally:
        reopened_engine.dispose()


def test_companion_messages_survive_database_reopen(tmp_path, monkeypatch):
    database_url = f"sqlite:///{tmp_path / 'persistent-companion-check.db'}"
    engine = create_engine(database_url, connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    session_factory = sessionmaker(autoflush=False, autocommit=False, bind=engine)

    def get_test_db():
        session = session_factory()
        try:
            yield session
        finally:
            session.close()

    monkeypatch.setattr(companion_service, "get_companion_provider", lambda: PersistedReplyProvider())
    app.dependency_overrides[get_db] = get_test_db
    try:
        with TestClient(app) as client:
            client.post(
                "/auth/signup",
                json={"full_name": "Chat Persistence", "email": "chat-persist@example.com", "password": "Password123!"},
            )
            login = client.post(
                "/auth/login",
                json={"email": "chat-persist@example.com", "password": "Password123!"},
            )
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
            conversation = client.post("/companion/conversations", headers=headers, json={})
            assert conversation.status_code == 201
            conversation_id = conversation.json()["id"]
            sent = client.post(
                f"/companion/conversations/{conversation_id}/messages",
                headers=headers,
                json={"content": "Remember this conversation.", "consent_to_ai_processing": True},
            )
            assert sent.status_code == 200
    finally:
        app.dependency_overrides.pop(get_db, None)
        engine.dispose()

    reopened_engine = create_engine(database_url, connect_args={"check_same_thread": False})
    try:
        with sessionmaker(bind=reopened_engine)() as session:
            stored_conversation = session.query(CompanionConversation).filter(CompanionConversation.id == UUID(conversation_id)).one()
            stored_messages = session.query(CompanionMessage).filter(CompanionMessage.conversation_id == stored_conversation.id).order_by(CompanionMessage.created_at).all()
            assert stored_conversation.title == "Remember this conversation."
            assert [message.role for message in stored_messages] == ["user", "assistant"]
    finally:
        reopened_engine.dispose()