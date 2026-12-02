from ai.sentiment import SentimentAnalyzer
from ai.trends import BehaviorTrendAnalyzer


def test_sentiment_analyzer():
    result = SentimentAnalyzer.analyze_text("I feel super happy, energetic and productive today!")
    assert result["sentiment_label"] == "positive"
    assert result["compound_score"] > 0.0
    assert "joy" in result["emotions"] or "productivity" in result["emotions"]


def test_behavior_trend_analyzer():
    moods = [{"mood_score": 5}, {"mood_score": 6}, {"mood_score": 8}, {"mood_score": 9}]
    trend = BehaviorTrendAnalyzer.calculate_mood_trends(moods)
    assert trend["rolling_avg_mood"] == 7.0
    assert trend["trend_direction"] == "improving"
    assert trend["sample_size"] == 4


def test_digital_twin_endpoint(client, auth_user_a):
    headers = auth_user_a["headers"]

    # Seed mood and journal entries
    client.post("/mood", headers=headers, json={"mood_score": 9, "note": "Great day!"})
    client.post("/journal", headers=headers, json={"title": "Gratitude", "content": "I am feeling thankful and joyful today."})

    res = client.get("/analytics/digital-twin", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert "state_summary" in data
    assert data["total_journals_analyzed"] >= 1
    assert data["total_mood_checks_analyzed"] >= 1


def test_core_journey_updates_dashboard_and_digital_twin(client, auth_user_a):
    headers = auth_user_a["headers"]
    for score in (5, 7, 9):
        response = client.post("/mood", headers=headers, json={"mood_score": score})
        assert response.status_code == 201

    journal = client.post(
        "/journal",
        headers=headers,
        json={"title": "A useful check-in", "content": "I feel calm, hopeful, and productive today."},
    )
    assert journal.status_code == 201

    dashboard = client.get("/dashboard", headers=headers)
    profile = client.get("/analytics/digital-twin", headers=headers)

    assert dashboard.status_code == 200
    assert dashboard.json()["current_digital_twin"]["mood_score"] == 7.0
    assert profile.status_code == 200
    assert profile.json()["total_journals_analyzed"] == 1
    assert profile.json()["average_mood_score"] == 7.0
