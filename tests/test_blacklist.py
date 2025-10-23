from fastapi.testclient import TestClient


def test_blacklisted_token_cannot_access(client: TestClient):
    # create a user and login
    payload = {"email": "blacklist1@example.com", "username": "bl1", "password": "pw"}
    r = client.post("/users/new", json=payload)
    assert r.status_code == 201

    lr = client.post("/auth/login", data={"username": payload["email"], "password": payload["password"]})
    assert lr.status_code == 200
    token = lr.json().get("access_token")
    assert token

    # use token to access protected route (should work)
    r1 = client.get("/auth/secret", headers={"Authorization": f"Bearer {token}"})
    assert r1.status_code == 200

    # logout to blacklist the token
    out = client.post("/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert out.status_code == 200

    # same token should no longer be authorized
    r2 = client.get("/auth/secret", headers={"Authorization": f"Bearer {token}"})
    assert r2.status_code == 401


def test_blacklist_does_not_invalidate_new_token(client: TestClient):
    # create user and login, then logout to blacklist token, then login again and ensure new token works
    payload = {"email": "blacklist2@example.com", "username": "bl2", "password": "pw"}
    r = client.post("/users/new", json=payload)
    assert r.status_code == 201

    lr = client.post("/auth/login", data={"username": payload["email"], "password": payload["password"]})
    assert lr.status_code == 200
    token1 = lr.json().get("access_token")
    assert token1

    # logout: blacklists token1
    out = client.post("/auth/logout", headers={"Authorization": f"Bearer {token1}"})
    assert out.status_code == 200

    # login again to receive a fresh token
    lr2 = client.post("/auth/login", data={"username": payload["email"], "password": payload["password"]})
    assert lr2.status_code == 200
    token2 = lr2.json().get("access_token")
    assert token2

    # the new token should be accepted
    r3 = client.get("/auth/secret", headers={"Authorization": f"Bearer {token2}"})
    assert r3.status_code == 200

    # old token still rejected
    r4 = client.get("/auth/secret", headers={"Authorization": f"Bearer {token1}"})
    assert r4.status_code == 401
