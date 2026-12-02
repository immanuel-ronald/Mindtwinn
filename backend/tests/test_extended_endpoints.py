from datetime import date, datetime, timezone
from app.utils.security import verify_password


def test_emotions_habits_sleep_activity_and_goals(client, auth_user_a):
    headers = auth_user_a["headers"]
    emotion = client.post("/emotions", headers=headers, json={"label": " Happy ", "intensity": 8})
    assert emotion.status_code == 201
    assert emotion.json()["label"] == "happy"
    emotion_id = emotion.json()["id"]
    assert client.get("/emotions", headers=headers).status_code == 200

    habit = client.post("/habits", headers=headers, json={"name": "Exercise", "target_count": 3})
    assert habit.status_code == 201
    habit_id = habit.json()["id"]
    assert client.patch(f"/habits/{habit_id}", headers=headers, json={"target_count": 4}).status_code == 200
    log = client.post(f"/habits/{habit_id}/logs", headers=headers, json={"completed": True, "logged_on": str(date.today())})
    assert log.status_code == 200
    assert client.get(f"/habits/{habit_id}/logs", headers=headers).status_code == 200
    assert client.get("/habits/summary", headers=headers).status_code == 200

    sleep = client.post("/sleep", headers=headers, json={"sleep_duration_hours": 7.5, "sleep_quality": 8, "bedtime": "2026-08-22T23:00:00Z", "wake_time": "2026-08-23T06:30:00Z"})
    assert sleep.status_code == 201
    sleep_id = sleep.json()["id"]
    assert client.get("/sleep", headers=headers).status_code == 200
    assert client.get("/sleep/summary", headers=headers).status_code == 200
    patch_sleep = client.patch(f"/sleep/{sleep_id}", headers=headers, json={"sleep_quality": 9})
    assert patch_sleep.status_code == 200
    assert patch_sleep.json()["sleep_quality"] == 9

    activity = client.post("/activities", headers=headers, json={"activity_type": "walking", "category": "cardio", "duration_minutes": 30, "intensity": 5, "occurred_at": "2026-08-23T08:00:00Z"})
    assert activity.status_code == 201
    assert activity.json()["category"] == "cardio"
    activity_id = activity.json()["id"]
    assert client.get("/activities", headers=headers).status_code == 200
    assert client.get("/activities/summary", headers=headers).status_code == 200
    patch_act = client.patch(f"/activities/{activity_id}", headers=headers, json={"duration_minutes": 45})
    assert patch_act.status_code == 200
    assert patch_act.json()["duration_minutes"] == 45

    goal = client.post("/goals", headers=headers, json={"title": "Read", "target_value": "10", "current_value": 2, "target_type": "monthly", "start_date": "2026-08-01", "end_date": "2026-08-31"})
    assert goal.status_code == 201
    assert goal.json()["start_date"] == "2026-08-01"
    goal_id = goal.json()["id"]
    assert client.patch(f"/goals/{goal_id}", headers=headers, json={"current_value": 5}).status_code == 200
    assert client.get("/goals/progress", headers=headers).status_code == 200

    # Test deletions
    assert client.delete(f"/sleep/{sleep_id}", headers=headers).status_code == 204
    assert client.delete(f"/activities/{activity_id}", headers=headers).status_code == 204
    assert client.delete(f"/emotions/{emotion_id}", headers=headers).status_code == 204
    assert client.delete(f"/goals/{goal_id}", headers=headers).status_code == 204


def test_dashboard_analytics_insights_recommendations_and_twin_history(client, auth_user_a):
    headers = auth_user_a["headers"]
    for score in (4, 6, 8):
        response = client.post("/mood", headers=headers, json={"mood_score": score, "stress_level": 10 - score, "energy_level": score})
        assert response.status_code == 201
    dashboard = client.get("/dashboard", headers=headers)
    assert dashboard.status_code == 200
    assert len(dashboard.json()["recent_mood"]) == 3
    assert dashboard.json()["mood_trend"]["sample_size"] == 3
    assert client.get("/analytics/weekly", headers=headers).status_code == 200
    assert client.get("/analytics/monthly", headers=headers).status_code == 200
    assert client.get("/analytics/mood", headers=headers).status_code == 200
    assert client.get("/analytics/sleep", headers=headers).status_code == 200
    assert client.get("/analytics/habits", headers=headers).status_code == 200
    trends_res = client.get("/analytics/trends", headers=headers)
    assert trends_res.status_code == 200
    assert "daily_series" in trends_res.json()
    assert "relationships" in trends_res.json()

    insight = client.post("/insights", headers=headers, json={"title": "Mood trend", "description": "Recent mood entries vary.", "category": "mood", "confidence": 0.7, "evidence": {"sample_size": 3}})
    assert insight.status_code == 201
    assert client.get("/insights", headers=headers).status_code == 200
    recommendation = client.post("/recommendations", headers=headers, json={"recommendation": "Keep logging", "reason": "More history improves patterns.", "priority": 1, "category": "wellness"})
    assert recommendation.status_code == 201
    assert client.get("/recommendations", headers=headers).status_code == 200

    twin = client.get("/digital-twin", headers=headers)
    assert twin.status_code == 200
    history = client.get("/digital-twin/history", headers=headers)
    assert history.status_code == 200
    assert len(history.json()) >= 1


def test_user_data_export_and_password_change(client, auth_user_a):
    headers = auth_user_a["headers"]
    export_res = client.get("/users/me/export", headers=headers)
    assert export_res.status_code == 200
    data = export_res.json()
    assert "user" in data
    assert "mood_entries" in data
    assert "journal_entries" in data
    assert "digital_twin" in data

    # Wrong current password fails
    bad_change = client.post("/auth/change-password", headers=headers, json={"current_password": "WrongPassword", "new_password": "BrandNewPassword123!"})
    assert bad_change.status_code == 400

    # Successful change
    change_res = client.post("/auth/change-password", headers=headers, json={"current_password": auth_user_a["user_data"]["password"], "new_password": "BrandNewPassword123!"})
    assert change_res.status_code == 200
    new_token = change_res.json()["access_token"]

    # Old token is invalidated because token_version incremented
    assert client.get("/users/me", headers=headers).status_code == 401
    # New token works
    assert client.get("/users/me", headers={"Authorization": f"Bearer {new_token}"}).status_code == 200


def test_companion_status_and_health(client, auth_user_a):
    headers = auth_user_a["headers"]
    status_res = client.get("/companion/status", headers=headers)
    assert status_res.status_code == 200
    assert "configured" in status_res.json()

    health_res = client.get("/health")
    assert health_res.status_code == 200
    assert health_res.json()["database"] == "connected"


def test_wellness_lists_are_scoped_to_authenticated_user(client, auth_user_a, auth_user_b):
    user_a = auth_user_a["headers"]
    user_b = auth_user_b["headers"]
    payloads = [
        ("/emotions", {"label": "focused", "intensity": 6}),
        ("/journal", {"content": "A private test reflection"}),
        ("/mood", {"mood_score": 7}),
        ("/habits", {"name": "Stretch", "target_count": 1}),
        ("/sleep", {"sleep_duration_hours": 7, "sleep_quality": 7, "bedtime": "2026-10-18T22:00:00Z", "wake_time": "2026-10-19T05:00:00Z"}),
        ("/activities", {"activity_type": "walking", "duration_minutes": 20, "intensity": 4, "occurred_at": "2026-10-18T08:00:00Z"}),
        ("/goals", {"title": "Read", "target_value": "5", "target_type": "weekly"}),
    ]

    created = {}
    for endpoint, payload in payloads:
        response = client.post(endpoint, headers=user_a, json=payload)
        assert response.status_code == 201
        created[endpoint] = response.json()

    for endpoint in ("/emotions", "/journal", "/mood", "/habits", "/sleep", "/activities", "/goals"):
        response = client.get(endpoint, headers=user_b)
        assert response.status_code == 200
        assert response.json() == []

    habit_id = created["/habits"]["id"]
    goal_id = created["/goals"]["id"]
    assert client.patch(f"/habits/{habit_id}", headers=user_b, json={"name": "Changed"}).status_code == 404
    assert client.post(f"/habits/{habit_id}/logs", headers=user_b, json={"completed": True}).status_code == 404
    assert client.patch(f"/goals/{goal_id}", headers=user_b, json={"title": "Changed"}).status_code == 404


def test_wellness_endpoints_reject_invalid_inputs(client, auth_user_a):
    headers = auth_user_a["headers"]
    invalid_requests = [
        ("/mood", {"mood_score": 11}),
        ("/emotions", {"label": "calm", "intensity": 0}),
        ("/journal", {"content": ""}),
        ("/habits", {"name": "", "target_count": 1}),
        ("/sleep", {"sleep_duration_hours": 0, "sleep_quality": 7, "bedtime": "2026-10-18T22:00:00Z", "wake_time": "2026-10-19T05:00:00Z"}),
        ("/activities", {"activity_type": "walking", "duration_minutes": 0, "intensity": 4, "occurred_at": "2026-10-18T08:00:00Z"}),
        ("/goals", {"title": "Read", "target_value": "5", "current_value": -1}),
    ]

    for endpoint, payload in invalid_requests:
        response = client.post(endpoint, headers=headers, json=payload)
        assert response.status_code == 422, (endpoint, response.text)
