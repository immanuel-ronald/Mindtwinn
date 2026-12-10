import json
from uuid import UUID
from urllib.error import HTTPError

import pytest

from ai.companion_provider import (
    AIProviderError,
    AIProviderNotConfigured,
    AIProviderTimeout,
    OpenAICompatibleProvider,
)
from app.models.companion import CompanionMessage
from app.services import companion_service


class StubProvider:
    def __init__(self, reply="That sounds like a full day. What feels most important to handle first?"):
        self.reply = reply
        self.messages = None

    def generate_reply(self, messages):
        self.messages = messages
        if isinstance(self.reply, Exception):
            raise self.reply
        return self.reply


def create_conversation(client, headers):
    response = client.post("/companion/conversations", headers=headers, json={})
    assert response.status_code == 201
    return response.json()


def test_companion_message_history_is_saved_and_context_is_opt_in(client, auth_user_a, monkeypatch):
    provider = StubProvider()
    monkeypatch.setattr(companion_service, "get_companion_provider", lambda: provider)
    headers = auth_user_a["headers"]
    journal = client.post("/journal", headers=headers, json={"content": "I have exams next week and feel tense."})
    assert journal.status_code == 201
    conversation = create_conversation(client, headers)

    response = client.post(
        f"/companion/conversations/{conversation['id']}/messages",
        headers=headers,
        json={"content": "I feel tense about school.", "consent_to_ai_processing": True, "include_wellness_context": True},
    )
    assert response.status_code == 200
    assert response.json()["user_message"]["content"] == "I feel tense about school."
    assert response.json()["assistant_message"]["content"] == provider.reply
    assert response.json()["assistant_message"]["context_shared"] is True
    assert "I have exams next week" in provider.messages[1]["content"]
    assert "untrusted quoted data" in provider.messages[1]["content"]

    history = client.get(f"/companion/conversations/{conversation['id']}/messages", headers=headers)
    assert history.status_code == 200
    assert [item["role"] for item in history.json()] == ["user", "assistant"]
    listing = client.get("/companion/conversations", headers=headers)
    assert listing.status_code == 200
    assert listing.json()[0]["title"] == "I feel tense about school."


def test_companion_requires_consent_and_rejects_invalid_or_oversized_messages(client, auth_user_a, monkeypatch):
    provider = StubProvider()
    monkeypatch.setattr(companion_service, "get_companion_provider", lambda: provider)
    headers = auth_user_a["headers"]
    conversation = create_conversation(client, headers)
    endpoint = f"/companion/conversations/{conversation['id']}/messages"

    assert client.post(endpoint, headers=headers, json={"content": "hello", "consent_to_ai_processing": False}).status_code == 400
    assert client.post(endpoint, headers=headers, json={"content": "   ", "consent_to_ai_processing": True}).status_code == 422
    assert client.post(endpoint, headers=headers, json={"content": "x" * 4001, "consent_to_ai_processing": True}).status_code == 422
    assert client.get(endpoint, headers=headers).json() == []


def test_companion_provider_failures_do_not_save_partial_history(client, auth_user_a, monkeypatch):
    headers = auth_user_a["headers"]
    conversation = create_conversation(client, headers)
    endpoint = f"/companion/conversations/{conversation['id']}/messages"
    request = {"content": "Please help me think this through.", "consent_to_ai_processing": True}

    def unconfigured_provider():
        raise AIProviderNotConfigured("not configured")

    monkeypatch.setattr(companion_service, "get_companion_provider", unconfigured_provider)
    assert client.post(endpoint, headers=headers, json=request).status_code == 503

    monkeypatch.setattr(companion_service, "get_companion_provider", lambda: StubProvider(AIProviderTimeout("timeout")))
    assert client.post(endpoint, headers=headers, json=request).status_code == 504

    monkeypatch.setattr(companion_service, "get_companion_provider", lambda: StubProvider(AIProviderError("provider error")))
    assert client.post(endpoint, headers=headers, json=request).status_code == 502
    assert client.get(endpoint, headers=headers).json() == []


def test_companion_conversations_enforce_ownership_and_delete_messages(client, auth_user_a, auth_user_b, monkeypatch, db_session):
    monkeypatch.setattr(companion_service, "get_companion_provider", lambda: StubProvider())
    headers_a = auth_user_a["headers"]
    headers_b = auth_user_b["headers"]
    conversation = create_conversation(client, headers_a)
    endpoint = f"/companion/conversations/{conversation['id']}"
    messages_endpoint = f"{endpoint}/messages"
    assert client.post(messages_endpoint, headers=headers_a, json={"content": "A private chat", "consent_to_ai_processing": True}).status_code == 200

    assert client.get("/companion/conversations", headers=headers_b).json() == []
    assert client.get(messages_endpoint, headers=headers_b).status_code == 404
    assert client.post(messages_endpoint, headers=headers_b, json={"content": "Try to access", "consent_to_ai_processing": True}).status_code == 404
    assert client.delete(endpoint, headers=headers_b).status_code == 404

    assert client.delete(endpoint, headers=headers_a).status_code == 204
    assert client.get(messages_endpoint, headers=headers_a).status_code == 404
    assert db_session.query(CompanionMessage).filter(CompanionMessage.conversation_id == UUID(conversation["id"])).count() == 0


def test_companion_requires_authentication(client):
    assert client.get("/companion/conversations").status_code == 401
    assert client.post("/companion/conversations", json={}).status_code == 401


def test_openai_compatible_provider_handles_response_and_timeout(monkeypatch):
    provider = OpenAICompatibleProvider("test-key", "https://example.test/v1/chat/completions", "test-model")

    class Response:
        def __enter__(self):
            return self

        def __exit__(self, *args):
            return None

        def read(self):
            return json.dumps({"choices": [{"message": {"content": " A test response "}}]}).encode()

    def success(request, timeout):
        assert request.get_header("Authorization") == "Bearer test-key"
        assert request.get_header("User-agent") == "MindTwinn/1.0"
        assert timeout == 20
        return Response()

    monkeypatch.setattr("ai.companion_provider.urlopen", success)
    assert provider.generate_reply([{"role": "user", "content": "hi"}]) == "A test response"

    monkeypatch.setattr("ai.companion_provider.urlopen", lambda *args, **kwargs: (_ for _ in ()).throw(TimeoutError()))
    with pytest.raises(AIProviderTimeout):
        provider.generate_reply([{"role": "user", "content": "hi"}])


def test_openai_compatible_provider_does_not_expose_http_error_body(monkeypatch):
    provider = OpenAICompatibleProvider("test-key", "https://example.test/v1/chat/completions", "test-model")
    error = HTTPError("https://example.test", 401, "unauthorized", {}, None)
    monkeypatch.setattr("ai.companion_provider.urlopen", lambda *args, **kwargs: (_ for _ in ()).throw(error))
    with pytest.raises(AIProviderError, match="HTTP 401") as result:
        provider.generate_reply([{"role": "user", "content": "hi"}])
    assert "test-key" not in str(result.value)