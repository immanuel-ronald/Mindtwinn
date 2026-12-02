def test_signup_and_login_flow(client):
    email = "newuser@example.com"
    password = "SecurePassword123"

    # Signup
    signup_res = client.post(
        "/auth/signup",
        json={"full_name": "New User", "email": email, "password": password}
    )
    assert signup_res.status_code == 201
    assert signup_res.json()["email"] == email

    # Invalid password login -> 401
    invalid_login = client.post(
        "/auth/login",
        json={"email": email, "password": "WrongPassword"}
    )
    assert invalid_login.status_code == 401

    # Valid login -> 200 with tokens
    login_res = client.post(
        "/auth/login",
        json={"email": email, "password": password}
    )
    assert login_res.status_code == 200
    data = login_res.json()
    assert "access_token" in data
    assert "refresh_token" in data
    assert data["token_type"] == "bearer"


def test_token_refresh(client, auth_user_a):
    refresh_token = auth_user_a["tokens"]["refresh_token"]

    refresh_res = client.post(
        "/auth/refresh",
        json={"refresh_token": refresh_token}
    )
    assert refresh_res.status_code == 200
    new_tokens = refresh_res.json()
    assert "access_token" in new_tokens
    assert "refresh_token" in new_tokens


def test_refresh_token_cannot_access_protected_routes(client, auth_user_a):
    response = client.get(
        "/users/me",
        headers={"Authorization": f"Bearer {auth_user_a['tokens']['refresh_token']}"},
    )

    assert response.status_code == 401
