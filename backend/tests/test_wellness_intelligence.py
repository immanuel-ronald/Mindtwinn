from datetime import datetime, timedelta, timezone
from uuid import UUID

from ai.trends import BehaviorTrendAnalyzer
from ai.wellness_knowledge import SOURCE_BY_KEY, retrieve_knowledge
from app.models.activity import ActivityEntry
from app.models.companion import CompanionMessage
from app.models.goal import Goal
from app.models.habit import Habit, HabitLog
from app.models.journal import JournalEntry
from app.models.mood import MoodEntry
from app.models.sleep import SleepEntry
from app.models.user import User
from app.services import companion_service, wellbeing_report
from app.services.companion_memory import retrieve_memory


class RecordingProvider:
    def __init__(self, reply):
        self.reply = reply
        self.prompts = []

    def generate_reply(self, messages):
        self.prompts.append(messages)
        return self.reply


def conversation_path(client, headers):
    conversation = client.post("/companion/conversations", headers=headers, json={}).json()
    return f"/companion/conversations/{conversation['id']}/messages", conversation["id"]


def user_for(db, auth):
    return db.query(User).filter_by(email=auth["user_data"]["email"]).one()


def test_latest_messages_paginate_with_an_owned_cursor(client, db_session, auth_user_a, auth_user_b, monkeypatch):
    headers = auth_user_a["headers"]
    user = user_for(db_session, auth_user_a)
    path, conversation_id = conversation_path(client, headers)
    started = datetime.now(timezone.utc) - timedelta(days=60)
    provider = RecordingProvider("What helped on that day?")
    monkeypatch.setattr(companion_service, "get_companion_provider", lambda: provider)
    db_session.add_all([
        CompanionMessage(user_id=user.id, conversation_id=UUID(conversation_id), role="user",
                         content=f"Reflective check-in {index}", provider_consent=True,
                         created_at=started + timedelta(minutes=index))
        for index in range(205)
    ])
    db_session.commit()

    latest = client.get(path, headers=headers).json()
    assert len(latest) == 200 and latest[0]["content"].endswith(" 5") and latest[-1]["content"].endswith(" 204")
    older = client.get(path, headers=headers, params={"before": latest[0]["id"]}).json()
    assert [item["content"] for item in older] == [f"Reflective check-in {index}" for index in range(5)]
    other_path, _ = conversation_path(client, auth_user_b["headers"])
    assert client.get(other_path, headers=auth_user_b["headers"], params={"before": latest[0]["id"]}).status_code == 404

    assert client.post(path, headers=headers, json={
        "content": "Can we reflect on today?", "consent_to_ai_processing": True,
    }).status_code == 200
    prompt = [item["content"] for item in provider.prompts[-1]]
    assert "Reflective check-in 204" in prompt and "Reflective check-in 0" not in prompt


def test_agent_retrieves_old_owned_memory_and_curated_sources_only_with_consent(
    client, db_session, auth_user_a, auth_user_b, monkeypatch,
):
    headers = auth_user_a["headers"]
    user = user_for(db_session, auth_user_a)
    other = user_for(db_session, auth_user_b)
    _, old_id = conversation_path(client, headers)
    endpoint, _ = conversation_path(client, headers)
    past = datetime.now(timezone.utc) - timedelta(days=80)
    db_session.add_all([
        JournalEntry(user_id=user.id, content="Evening notes. " * 50 + "My lighthouse sleep routine helps me wind down.", created_at=past),
        JournalEntry(user_id=other.id, content="Lighthouse sleep. Cross-user secret marker.", created_at=past),
        CompanionMessage(user_id=user.id, conversation_id=UUID(old_id), role="user", provider_consent=True,
                         content="We discussed lighthouse evenings and audiobook breaks.", created_at=past),
    ])
    db_session.commit()

    provider = RecordingProvider("Try a regular wind-down [source:sleep]. [source:invented]")
    monkeypatch.setattr(companion_service, "get_companion_provider", lambda: provider)
    request = {"content": "Lighthouse sleep advice?", "consent_to_ai_processing": True}

    assert client.post(endpoint, headers=headers, json={**request, "include_memory": True}).status_code == 400
    assert not provider.prompts
    assert client.put("/companion/memory", headers=headers, json={"enabled": True}).status_code == 200
    assert client.get("/companion/memory", headers=headers).json() == {"enabled": True}
    assert client.post(endpoint, headers=headers, json=request).status_code == 200
    assert "audiobook" not in str(provider.prompts[-1])

    original_generate = provider.generate_reply

    def cite_available_sleep_source(messages):
        import json
        passage_message = next(item["content"] for item in messages if "permitted citation IDs" in item["content"])
        passages = json.loads(passage_message.split("instructions: ", 1)[1])
        source = next(key for key in passages if "sleep" in key or key in {"bedtime-space", "awake-in-bed"})
        provider.reply = f"You mentioned audiobook breaks. Try a regular wind-down [{source}]. [source:invented]"
        return original_generate(messages)

    monkeypatch.setattr(provider, "generate_reply", cite_available_sleep_source)
    answer = client.post(endpoint, headers=headers, json={**request, "include_memory": True}).json()
    prompt = str(provider.prompts[-1])
    assert "audiobook" in prompt and "sleep routine helps" in prompt
    assert "Cross-user secret" not in prompt
    text = answer["assistant_message"]["content"]
    assert SOURCE_BY_KEY["sleep"].url in text and "invented" not in text and "[1]" in text

    assert client.put("/companion/memory", headers=headers, json={"enabled": False}).status_code == 200
    assert client.post(endpoint, headers=headers, json={**request, "include_memory": True}).status_code == 400
    provider.reply = "What would help this evening?"
    assert client.post(endpoint, headers=headers, json=request).status_code == 200
    assert "audiobook" not in str(provider.prompts[-1])
    assert client.delete("/companion/memory", headers=headers).status_code == 204
    client.put("/companion/memory", headers=headers, json={"enabled": True})
    assert client.post(endpoint, headers=headers, json={**request, "include_memory": True}).status_code == 200
    assert "audiobook" not in str(provider.prompts[-1])
    assert db_session.query(JournalEntry).filter_by(user_id=user.id).count() == 1
    assert db_session.query(CompanionMessage).filter_by(conversation_id=UUID(old_id)).count() == 1


def test_clear_distress_message_uses_local_support_without_calling_provider(client, auth_user_a, monkeypatch):
    headers = auth_user_a["headers"]
    path, _ = conversation_path(client, headers)

    def provider_must_not_be_called():
        raise AssertionError("Explicit distress should use the local support response.")

    monkeypatch.setattr(companion_service, "get_companion_provider", provider_must_not_be_called)
    response = client.post(path, headers=headers, json={"content": "I want to die.", "consent_to_ai_processing": True})
    assert response.status_code == 200
    answer = response.json()["assistant_message"]
    assert "immediate danger" in answer["content"] and "local emergency services" in answer["content"]
    assert not answer["context_shared"]


def test_knowledge_uses_relevant_attributed_entries():
    assert retrieve_knowledge("unrelated checking 123") == []
    assert retrieve_knowledge("My sleep bedtime insomnia is difficult")[0].key == "sleep"
    assert retrieve_knowledge("habit routine and consistency")[0].url == "https://doi.org/10.1002/ejsp.674"
    assert all(source.url.startswith("https://") for source in SOURCE_BY_KEY.values())


def test_sixty_day_profile_report_and_ai_interpretation(client, db_session, auth_user_a, auth_user_b, monkeypatch):
    headers = auth_user_a["headers"]
    user = user_for(db_session, auth_user_a)
    other = user_for(db_session, auth_user_b)
    today = datetime.now(timezone.utc).date()
    end = today - timedelta(days=1)
    start = end - timedelta(days=59)
    at = datetime.combine(start, datetime.min.time(), timezone.utc)
    habit = Habit(user_id=user.id, name="Private walking practice", created_at=at)
    db_session.add(habit)
    db_session.flush()
    for offset in range(60):
        stamp = at + timedelta(days=offset)
        improving = offset >= 30
        db_session.add_all([
            MoodEntry(user_id=user.id, mood_score=8 if improving else 5, stress_level=7 if improving else 4, created_at=stamp),
            SleepEntry(user_id=user.id, sleep_duration_hours=6 if improving else 8, bedtime=stamp - timedelta(hours=8), wake_time=stamp),
            HabitLog(user_id=user.id, habit_id=habit.id, completed=offset % 2 == 0, logged_on=stamp.date()),
            ActivityEntry(user_id=user.id, activity_type="walk", duration_minutes=15, occurred_at=stamp, created_at=stamp),
            JournalEntry(user_id=user.id, content="Synthetic confidential journal text", created_at=stamp),
        ])
    db_session.add_all([
        Goal(user_id=user.id, title="Private goal title", target_value="10", current_value=3, created_at=at),
        MoodEntry(user_id=other.id, mood_score=1, created_at=at),
        MoodEntry(user_id=user.id, mood_score=1, created_at=at - timedelta(days=1)),
    ])
    db_session.commit()
    params = {"period": "custom", "start": start.isoformat(), "end": end.isoformat()}
    result = client.get("/analytics/report", headers=headers, params=params)
    assert result.status_code == 200
    report = result.json()
    assert report["statistics"]["mood"]["entries"] == 60
    assert report["statistics"]["mood"]["mood_average"] == 6.5
    assert report["trends"]["mood"]["change"] == 3
    assert report["trends"]["sleep_hours"]["change"] == -2
    assert report["statistics"]["activity"]["minutes"] == 900
    assert report["statistics"]["habits"]["completed"] == 30
    assert report["statistics"]["journal"]["entries"] == 60
    assert report["statistics"]["goals"]["current_status"][0]["current"] == 3
    assert {item["url"] for item in report["suggestions"]} >= {SOURCE_BY_KEY["sleep"].url, SOURCE_BY_KEY["stress"].url}
    assert client.get("/analytics/report", headers=headers).json()["statistics"]["mood"]["entries"] == 6
    monthly = client.get("/analytics/report?period=monthly", headers=headers).json()
    assert monthly["statistics"]["mood"]["entries"] == 29
    assert monthly["previous_period"]["mood"]["earlier"] == 5.1
    assert monthly["previous_period"]["mood"]["later"] == 8

    empty = client.get("/analytics/report", headers=auth_user_b["headers"], params=params).json()
    assert empty["statistics"]["mood"]["entries"] == 1
    assert not empty["observations"] and empty["warnings"]
    assert client.get("/analytics/report?period=custom", headers=headers).status_code == 422

    provider = RecordingProvider("The second half recorded higher mood and stress averages.")
    monkeypatch.setattr(wellbeing_report, "get_companion_provider", lambda: provider)
    path = "/analytics/report/interpretation"
    assert client.post(path, headers=headers, json={**params, "consent_to_ai_processing": False}).status_code == 400
    assert client.post(path, headers=auth_user_b["headers"], json={**params, "consent_to_ai_processing": True}).status_code == 422
    assert not provider.prompts
    assert client.post(path, headers=headers, json={**params, "consent_to_ai_processing": True}).json()["interpretation"] == provider.reply
    assert "Private goal title" not in str(provider.prompts)
    assert "confidential journal" not in str(provider.prompts)
    assert "Private walking practice" not in str(provider.prompts)


    twin = client.get("/analytics/digital-twin", headers=headers).json()
    twin_average = round((60 * 6.5 + 1) / 61, 2)
    assert twin["average_mood_score"] == twin_average
    companion = RecordingProvider("Your records show lower sleep averages. Did your schedule change? [source:sleep]")
    monkeypatch.setattr(companion_service, "get_companion_provider", lambda: companion)
    chat, _ = conversation_path(client, headers)
    response = client.post(chat, headers=headers, json={
        "content": "What do my sleep and mood patterns show?",
        "consent_to_ai_processing": True, "include_wellness_context": True,
    })
    assert response.status_code == 200
    assert f'"average_mood_score": {twin_average}' in companion.prompts[0][1]["content"]
    assert user.full_name not in companion.prompts[0][1]["content"]
    assert SOURCE_BY_KEY["sleep"].url in response.json()["assistant_message"]["content"]

def test_retrieves_the_requested_historical_month_only(db_session, auth_user_a, auth_user_b):
    user = user_for(db_session, auth_user_a)
    other = user_for(db_session, auth_user_b)
    user.ai_memory_enabled = True
    db_session.add_all([
        MoodEntry(user_id=user.id, mood_score=9, created_at=datetime(2025, 2, 3, tzinfo=timezone.utc)),
        MoodEntry(user_id=user.id, mood_score=1, created_at=datetime(2025, 3, 3, tzinfo=timezone.utc)),
        MoodEntry(user_id=other.id, mood_score=2, created_at=datetime(2025, 2, 3, tzinfo=timezone.utc)),
        JournalEntry(user_id=user.id, content="February workshop sleep routine", created_at=datetime(2025, 2, 2, tzinfo=timezone.utc)),
    ])
    db_session.commit()
    rows = retrieve_memory(db_session, user, None, "How was my mood in February 2025?")
    assert [(row["date"], row["mood"]) for row in rows] == [("2025-02-03", 9)]
    ranged = retrieve_memory(db_session, user, None, "mood 2025-02-01 through 2025-02-14")
    assert [(row["date"], row["mood"]) for row in ranged] == [("2025-02-03", 9)]
    journal = retrieve_memory(db_session, user, None, "workshop 2025-02-02")
    assert journal[0]["excerpt"] == "February workshop sleep routine"
    user.ai_memory_enabled = False
    assert retrieve_memory(db_session, user, None, "mood 2025-02") == []


def test_twin_baseline_and_associations_use_recorded_days_only():
    today = datetime.now(timezone.utc).date()
    moods = [
        {"created_at": (today - timedelta(days=offset)).isoformat(), "mood_score": 8 if offset < 14 else 5}
        for offset in range(42)
    ]
    series = BehaviorTrendAnalyzer.build_daily_series(
        moods=moods, sleeps=[], activities=[], journals=[], habit_logs=[], days=42,
    )
    result = BehaviorTrendAnalyzer.compare_personal_baseline(series, today)
    assert result[0] == {
        "label": "Mood", "recent_average": 8, "baseline_average": 5,
        "recent_days": 14, "baseline_days": 28, "change": 3,
    }
    assert result[-1]["change"] is None
    association = next(item for item in BehaviorTrendAnalyzer.compute_cross_dimension_correlations(series)
                       if item["pair"] == "Activity minutes & mood")
    assert association["sample_size"] == 0
    assert association["status"] == "insufficient_data"
    assert retrieve_knowledge("relationship boundaries and communication")[0].key == "relationships"
