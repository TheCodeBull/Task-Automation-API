def test_signup_creates_user(client):
    response = client.post(
        "/auth/signup",
        json={"email": "alice@example.com", "password": "strongpassword1"},
    )
    assert response.status_code == 201
    data = response.json()
    assert data["email"] == "alice@example.com"
    assert "id" in data
    # password should never come back in the response
    assert "password" not in data


def test_signup_rejects_duplicate_email(client):
    client.post("/auth/signup", json={"email": "bob@example.com", "password": "password123"})
    response = client.post("/auth/signup", json={"email": "bob@example.com", "password": "password123"})
    assert response.status_code == 400


def test_login_with_correct_credentials_returns_token(client):
    client.post("/auth/signup", json={"email": "carol@example.com", "password": "password123"})
    response = client.post(
        "/auth/login",
        data={"username": "carol@example.com", "password": "password123"},
    )
    assert response.status_code == 200
    assert "access_token" in response.json()


def test_login_with_wrong_password_fails(client):
    client.post("/auth/signup", json={"email": "dave@example.com", "password": "password123"})
    response = client.post(
        "/auth/login",
        data={"username": "dave@example.com", "password": "wrongpassword"},
    )
    assert response.status_code == 401
