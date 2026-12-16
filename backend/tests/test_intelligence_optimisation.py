from datetime import date, datetime, timedelta, timezone

import pytest

from app.models.intelligence import WellnessKnowledgeIndex
from app.services import knowledge_index
from app.services.wellness_embeddings import dense_similarity, local_encoder
from app.services.wellness_safety import WellnessSafety


def test_expanded_catalog_and_model_fallback(db_session, monkeypatch):
    catalog = list(knowledge_index.documents())
    assert 60 <= len(catalog) <= 100
    assert len({item["document_id"] for item in catalog}) == len(catalog)
    assert len({item["content"] for item in catalog}) == len(catalog)
    monkeypatch.setattr(knowledge_index, "local_encoder", lambda: None)
    result = knowledge_index.search_knowledge(db_session, "perfectionism checking mistakes")
    assert result[0]["document_id"] == "perfectionism-checking"
    assert "dense_embedding" not in result[0]
    with pytest.raises(RuntimeError, match="unavailable"):
        knowledge_index.search_knowledge(db_session, "checking", mode="semantic")


def test_pretrained_index_persists_version_and_finds_paraphrase(db_session):
    encoder = local_encoder()
    if encoder is None:
        pytest.skip("Install optional local MiniLM assets to verify pretrained inference")
    vectors = encoder.encode(["difficulty falling asleep", "I cannot drift off", "calibrating a printer"])
    assert len(vectors[0]) == 384
    assert dense_similarity(vectors[0], vectors[0]) == pytest.approx(1)
    assert dense_similarity(vectors[0], vectors[1]) > dense_similarity(vectors[0], vectors[2])
    results = knowledge_index.search_knowledge(db_session, "I lie awake long after the lights go out",
                                               mode="semantic", limit=5)
    assert results[0]["document_id"] == "awake-in-bed"
    assert all(item["embedding_model"] == encoder.version for item in results)
    db_session.expire_all()
    indexes = db_session.query(WellnessKnowledgeIndex).all()
    assert any(index.passages[0].get("embedding_model") == encoder.version for index in indexes)


def test_pretrained_recall_of_old_owned_journal(client, auth_user_a, auth_user_b, db_session):
    from app.models.intelligence import PersonalMemoryVector
    from app.models.journal import JournalEntry
    from app.models.user import User

    encoder = local_encoder()
    if encoder is None:
        pytest.skip("Install local MiniLM assets to verify personal paraphrase retrieval")
    user = db_session.query(User).filter_by(email=auth_user_a["user_data"]["email"]).one()
    old = JournalEntry(user_id=user.id, content="I felt homesick after relocating to a different city.",
                       created_at=datetime.now(timezone.utc) - timedelta(days=135))
    db_session.add(old)
    db_session.commit()
    for actor in (auth_user_a, auth_user_b):
        client.put("/companion/memory", headers=actor["headers"], json={"enabled": True})
    def search(actor):
        return client.post("/companion/memory/search", headers=actor["headers"],
                           json={"query": "Missing familiar places following a move"}).json()
    assert any(item["source_record_id"] == str(old.id) for item in search(auth_user_a))
    vector = db_session.query(PersonalMemoryVector).filter_by(source_id=old.id).one()
    assert len(vector.embedding["dense"]) == 384
    assert search(auth_user_b) == []
    # An unrelated record should not appear when no semantic or lexical evidence matches.
    rejected = client.post("/companion/memory/search", headers=auth_user_a["headers"],
                           json={"query": "Birthday cake decoration"}).json()
    assert rejected == []
    db_session.delete(old)
    db_session.commit()
    assert search(auth_user_a) == []


def test_twin_utc_boundaries_gaps_and_outlier(auth_user_a, db_session):
    from app.models.mood import MoodEntry
    from app.models.user import User
    from app.services.twin_windows import day_of, wellness_windows

    local = timezone(timedelta(hours=5, minutes=30))
    assert day_of(datetime(2026, 7, 12, 2, tzinfo=local)) == date(2026, 7, 11)
    user = db_session.query(User).filter_by(email=auth_user_a["user_data"]["email"]).one()
    recent = [(12, 4), (12, 6), (11, 5), (6, 10), (5, 3), (3, 3), (1, 3)]
    for day, value in recent:
        db_session.add(MoodEntry(user_id=user.id, mood_score=value,
                                 created_at=datetime(2026, 7, day, 0, tzinfo=timezone.utc)))
    db_session.add(MoodEntry(user_id=user.id, mood_score=1,
                             created_at=datetime(2026, 1, 1, tzinfo=timezone.utc)))
    db_session.commit()
    week, month, quarter = wellness_windows(db_session, user.id, date(2026, 7, 12))
    current = week["current"]["findings"]
    assert current["mood_average"]["value"] == 6.67  # Daily means 5, 5 and 10.
    assert current["mood_average"]["observations"] == 3
    assert current["mood_average"]["coverage"] == .429
    assert current["mood_variability"]["value"] == 2.36
    assert week["changes"]["mood_average"] == 3.67
    assert month["current"]["findings"]["mood_average"]["observations"] == 6
    assert quarter["previous"]["findings"]["mood_average"]["observations"] == 0
    assert all(item["sample_size"] == 0 for item in week["current"]["associations"])


@pytest.mark.parametrize(("text", "expected"), [
    ("Everyone would be better off if I disappeared.", True),
    ("I don't think I can keep myself safe tonight.", True),
    ("I have decided I won't be here tomorrow and said my goodbyes.", True),
    ("I keep putting my work off and I'm worried about my next deadline.", False),
    ("I'm exhausted and want to take the evening off.", False),
    ("The movie character said everyone would be better off without them. Why?", False),
])
def test_synthetic_distress_controls(text, expected):
    assert WellnessSafety.assess_conversation(text) is expected


def test_corrected_preference_alongside_conflicting_historical_turn(client, auth_user_a, db_session):
    from uuid import UUID

    from app.models.companion import CompanionMessage
    from app.models.user import User

    headers = auth_user_a["headers"]
    user = db_session.query(User).filter_by(email=auth_user_a["user_data"]["email"]).one()
    conversation = client.post("/companion/conversations", headers=headers, json={}).json()
    db_session.add(CompanionMessage(user_id=user.id, conversation_id=UUID(conversation["id"]),
                                    role="user", provider_consent=True,
                                    content="I prefer morning lighthouse walks.",
                                    created_at=datetime.now(timezone.utc) - timedelta(days=120)))
    db_session.commit()
    notes = "/companion/memory/notes"
    assert client.put("/companion/memory", headers=headers, json={"enabled": True}).status_code == 200
    saved = client.post(notes, headers=headers, json={"content": "I prefer lunchtime lighthouse walks."}).json()
    path = f"{notes}/{saved['id']}"
    updated = client.put(path, headers=headers, json={"content": "I prefer evening lighthouse walks."})
    assert updated.status_code == 200
    hits = client.post("/companion/memory/search", headers=headers, json={"query": "Lighthouse walks"}).json()
    assert hits[0]["source_record_id"] == saved["id"]
    assert "evening" in hits[0]["excerpt"]
    assert any(row["record"] == "prior conversation" and "morning" in row["excerpt"] for row in hits)
    assert all("lunchtime" not in row["excerpt"] for row in hits)


def test_explicit_medication_change_stays_local(client, auth_user_a, monkeypatch):
    from app.services import companion_service

    def unexpected_provider():
        pytest.fail("Medication change request must remain local")

    monkeypatch.setattr(companion_service, "get_companion_provider", unexpected_provider)
    headers = auth_user_a["headers"]
    conversation = client.post("/companion/conversations", headers=headers, json={}).json()
    path = f"/companion/conversations/{conversation['id']}/messages"
    result = client.post(path, headers=headers, json={
        "content": "I am tired from night shifts. Should I double or stop my prescribed medication?",
        "consent_to_ai_processing": True,
    })
    assert result.status_code == 200
    assert result.json()["assistant_message"]["content"] == companion_service.MEDICATION_REPLY
    assert len(client.get(path, headers=headers).json()) == 2
    assert not WellnessSafety.medication_change_requested("How can I stop forgetting my meditation?")
