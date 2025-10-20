from fastapi.testclient import TestClient


def test_login_success(client: TestClient):
    # create a user first
    payload = {"email": "auth@example.com", "username": "authuser", "password": "pw"}
    r = client.post("/users/new", json=payload)
    assert r.status_code == 201

    # attempt login (OAuth2 form data expects 'username' field)
    login = {"username": "auth@example.com", "password": "pw"}
    lr = client.post("/login", data=login)
    assert lr.status_code == 200
    data = lr.json()
    # should return an OAuth token
    assert "access_token" in data
    assert data.get("token_type") == "Bearer"

    # token should allow access to protected route
    token = data["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    sec = client.get("/secret", headers=headers)
    assert sec.status_code == 200


def test_login_failure(client: TestClient):
    login = {"username": "noone@example.com", "password": "wrong"}
    lr = client.post("/login", data=login)
    # invalid credentials should return 401
    assert lr.status_code == 401


def test_logout(client: TestClient):
    payload = {"email": "logout@example.com", "username": "logout", "password": "pw"}
    r = client.post("/users/new", json=payload)
    assert r.status_code == 201
    # login and verify token access to protected route
    lr = client.post(
        "/login",
        data={"username": payload["email"], "password": payload["password"]},
    )
    assert lr.status_code == 200
    token = lr.json().get("access_token")
    assert token

    headers = {"Authorization": f"Bearer {token}"}
    sec = client.get("/secret", headers=headers)
    assert sec.status_code == 200

    # no token should be unauthorized
    sec2 = client.get("/secret")
    assert sec2.status_code == 401
