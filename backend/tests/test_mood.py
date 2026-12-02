def test_mood_log_lifecycle(client, auth_user_a, auth_user_b):
    headers = auth_user_a["headers"]

    # 1. Log mood entry
    create_res = client.post(
        "/mood",
        headers=headers,
        json={
            "mood_score": 8,
            "energy_level": 7,
            "stress_level": 3,
            "note": "Felt productive today!",
            "tags": ["coding", "exercise"]
        }
    )
    assert create_res.status_code == 201
    mood_entry = create_res.json()
    mood_id = mood_entry["id"]
    assert mood_entry["mood_score"] == 8

    # 2. List moods
    list_res = client.get("/mood", headers=headers)
    assert list_res.status_code == 200
    assert len(list_res.json()) >= 1

    # 3. Get mood stats
    stats_res = client.get("/mood/stats?days=30", headers=headers)
    assert stats_res.status_code == 200
    stats = stats_res.json()
    assert stats["total_entries"] >= 1
    assert stats["avg_mood_score"] == 8.0

    # 4. User B attempt cross-access -> 404
    cross_res = client.get(f"/mood/{mood_id}", headers=auth_user_b["headers"])
    assert cross_res.status_code == 404

    # 5. Delete mood
    del_res = client.delete(f"/mood/{mood_id}", headers=headers)
    assert del_res.status_code == 204
