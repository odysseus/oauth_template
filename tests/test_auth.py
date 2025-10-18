from fastapi.testclient import TestClient


def test_login_success(client: TestClient):
    # create a user first
    payload = {"email": "auth@example.com", "username": "authuser", "password": "pw"}
    r = client.post("/users/new", json=payload)
    assert r.status_code == 201

    # attempt login
    login = {"email": "auth@example.com", "password": "pw"}
    lr = client.post("/login", json=login)
    assert lr.status_code == 200
    data = lr.json()
    assert data["status"] == "success"

    # cookie should be set
    assert "session_id" in lr.cookies


def test_login_failure(client: TestClient):
    login = {"email": "noone@example.com", "password": "wrong"}
    lr = client.post("/login", json=login)
    assert lr.status_code == 200
    data = lr.json()
    assert data["status"] == "failure"
    assert "session_id" not in lr.cookies


def test_logout(client: TestClient):
    payload = {"email": "logout@example.com", "username": "logout", "password": "pw"}
    r = client.post("/users/new", json=payload)
    assert r.status_code == 201

    # login
    lr = client.post(
        "/login", json={"email": payload["email"], "password": payload["password"]}
    )
    assert lr.status_code == 200
    assert lr.json()["status"] == "success"
    assert "session_id" in lr.cookies
    session_id = lr.cookies.get("session_id")

    # logout (pass cookie)
    headers = {"cookie": f"session_id={session_id}"}
    out = client.post("/logout", headers=headers)
    assert out.status_code == 200
    assert out.json()["status"] == "success"

    # session should no longer be visible
    sess = client.get("/session", headers=headers)
    assert sess.status_code == 404
