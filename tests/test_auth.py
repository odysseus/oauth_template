from fastapi.testclient import TestClient


def test_login_success(client: TestClient, token_headers):
    # create a user first
    payload = {"email": "auth@example.com", "username": "authuser", "password": "pw"}
    r = client.post("/users/new", json=payload)
    assert r.status_code == 201

    # attempt login (OAuth2 form data expects 'username' field)
    login = {"username": "auth@example.com", "password": "pw"}
    lr = client.post("/auth/login", data=login)
    assert lr.status_code == 200
    data = lr.json()
    # should return an OAuth token
    assert "access_token" in data
    assert data.get("token_type") == "Bearer"

    # token should allow access to protected route
    headers = token_headers(payload)  # use the same payload we created the user with
    sec = client.get("/auth/secret", headers=headers)
    assert sec.status_code == 200


def test_login_failure(client: TestClient):
    login = {"username": "noone@example.com", "password": "wrong"}
    lr = client.post("/auth/login", data=login)
    # invalid credentials should return 401
    assert lr.status_code == 401


def test_logout(client: TestClient, token_headers):
    """Test that logout invalidates the token."""
    payload = {"email": "logout@example.com", "username": "logout", "password": "pw"}
    r = client.post("/users/new", json=payload)
    assert r.status_code == 201

    # login and verify token works for protected route
    headers = token_headers(payload)
    sec = client.get("/auth/secret", headers=headers)
    assert sec.status_code == 200

    # logout should succeed
    out = client.post("/auth/logout", headers=headers)
    assert out.status_code == 200
    assert out.json()["status"] == "success"

    # token should now be invalid
    sec2 = client.get("/auth/secret", headers=headers)
    assert sec2.status_code == 401

    # and login should give us a new working token
    new_headers = token_headers(payload)
    sec3 = client.get("/auth/secret", headers=new_headers)
    assert sec3.status_code == 200
