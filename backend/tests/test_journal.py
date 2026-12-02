def test_journal_crud_and_tag_search(client, auth_user_a, auth_user_b):
    headers = auth_user_a["headers"]

    # 1. Create journal
    create_res = client.post(
        "/journal",
        headers=headers,
        json={
            "title": "MindTwin Architecture",
            "content": "Building the AI digital twin data collection engine today.",
            "tags": ["mindtwin", "architecture"],
            "is_private": True
        }
    )
    assert create_res.status_code == 201
    entry = create_res.json()
    journal_id = entry["id"]

    # 2. Search tag (tests cast(String) fix without NameError crash)
    tag_search_res = client.get("/journal/search?tag=architecture", headers=headers)
    assert tag_search_res.status_code == 200
    assert len(tag_search_res.json()) == 1

    # 3. Keyword search
    query_search_res = client.get("/journal/search?q=digital", headers=headers)
    assert query_search_res.status_code == 200
    assert len(query_search_res.json()) == 1

    # 4. User B cross-user security check -> 404
    cross_res = client.get(f"/journal/{journal_id}", headers=auth_user_b["headers"])
    assert cross_res.status_code == 404

    # 5. Delete journal
    del_res = client.delete(f"/journal/{journal_id}", headers=headers)
    assert del_res.status_code == 204
