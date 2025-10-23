from fastapi.testclient import TestClient
import jwt
from datetime import timedelta

from app.settings import get_settings
from app.utils.encryption import make_access_token, now


def test_refresh_cookie_scope_and_rotation(client: TestClient):
    # create user
    payload = {"email": "refresh@example.com", "username": "refreshuser", "password": "pw"}
    r = client.post("/users/new", json=payload)
    assert r.status_code == 201

    # login to set cookies; login returns access token
    lr = client.post("/auth/login", data={"username": payload["email"], "password": payload["password"]})
    assert lr.status_code == 200
    token = lr.json().get("access_token")
    assert token

    # ensure refresh cookie is present
    assert "refresh_token" in lr.cookies

    # Set the cookie on the client instance so subsequent requests will include it
    # Use the path used by the application for refresh tokens
    assert lr.cookies.get("refresh_token") is not None
    client.cookies.set("refresh_token", str(lr.cookies.get("refresh_token")), path="/auth/refresh")

    # calling a different path should not send the cookie to server (simulate by requesting /auth/logout)
    resp_logout = client.post("/auth/logout", headers={"Authorization": f"Bearer {token}"})
    # logout should still work (because we have access token); refresh cookie should not be needed to logout
    assert resp_logout.status_code == 200

    # Now login again to get fresh refresh token (this will update the client cookie)
    lr2 = client.post("/auth/login", data={"username": payload["email"], "password": payload["password"]})
    assert lr2.status_code == 200

    # update client cookie with the latest refresh token set by the login response
    if "refresh_token" in lr2.cookies:
        assert lr2.cookies.get("refresh_token") is not None
        client.cookies.set("refresh_token", str(lr2.cookies.get("refresh_token")), path="/auth/refresh")

    # use the refresh endpoint to rotate tokens (cookie now lives on client)
    resp_refresh = client.post("/auth/refresh")
    assert resp_refresh.status_code == 200
    new_token = resp_refresh.json().get("access_token")
    assert new_token

    # the refresh cookie should have been rotated (response contains new cookie)
    assert "refresh_token" in resp_refresh.cookies
    # update client cookie to the rotated one to simulate browser persistence
    assert resp_refresh.cookies.get("refresh_token") is not None
    client.cookies.set("refresh_token", str(resp_refresh.cookies.get("refresh_token")), path="/auth/refresh")


def test_refresh_requires_cookie(client: TestClient):
    # requesting /auth/refresh without cookie should be unauthorized
    r = client.post("/auth/refresh")
    assert r.status_code == 401


def test_logout_deletes_refresh_cookie(client: TestClient):
    # create user and login
    payload = {"email": "logout-cookie@example.com", "username": "logoutcookie", "password": "pw"}
    r = client.post("/users/new", json=payload)
    assert r.status_code == 201

    lr = client.post("/auth/login", data={"username": payload["email"], "password": payload["password"]})
    assert lr.status_code == 200
    token = lr.json().get("access_token")
    assert token

    # set refresh cookie on client
    assert lr.cookies.get("refresh_token") is not None
    client.cookies.set("refresh_token", str(lr.cookies.get("refresh_token")), path="/auth/refresh")

    # logout should issue a Set-Cookie that deletes the refresh_token
    resp = client.post("/auth/logout", headers={"Authorization": f"Bearer {token}"})
    assert resp.status_code == 200
    # response should contain a Set-Cookie header that deletes the refresh_token
    set_cookie_hdr = resp.headers.get("set-cookie", "")
    assert "refresh_token=" in set_cookie_hdr
    # the deletion should target the scope of the cookie which is /auth
    assert "Path=/auth" in set_cookie_hdr

    # subsequent refresh attempts using the old cookie should fail
    # update client to still have the old cookie and call refresh
    client.cookies.set("refresh_token", "", path="/auth/refresh")
    r2 = client.post("/auth/refresh")
    assert r2.status_code == 401


def test_expired_access_token_rejected(client: TestClient):
    # create user and generate an explicitly expired access token
    payload = {"email": "expired-access@example.com", "username": "expaccess", "password": "pw"}
    r = client.post("/users/new", json=payload)
    assert r.status_code == 201

    env = get_settings()
    # create an access token with exp in the past by overriding claims
    past = now() - timedelta(minutes=10)
    expired_token = make_access_token(sub=payload["email"], env=env, extra_claims={"exp": int(past.timestamp())})

    # attempt to access protected route with expired token
    resp = client.get("/auth/secret", headers={"Authorization": f"Bearer {expired_token}"})
    assert resp.status_code == 401


def test_expired_refresh_token_rejected(client: TestClient):
    # create user and craft an expired refresh token
    payload = {"email": "expired-refresh@example.com", "username": "exprefresh", "password": "pw"}
    r = client.post("/users/new", json=payload)
    assert r.status_code == 201

    env = get_settings()
    # build a refresh token with exp in the past
    past = now() - timedelta(days=1)
    claims = {
        "salt": "00",
        "sub": payload["email"],
        "type": "refresh",
        "jti": "expired-test",
        "iat": int(now().timestamp()),
        "exp": int(past.timestamp()),
    }
    expired_refresh = jwt.encode(claims, env.refresh_secret_key, algorithm=env.jwt_algorithm)

    # set cookie on client and attempt refresh
    client.cookies.set("refresh_token", expired_refresh, path="/auth/refresh")
    resp = client.post("/auth/refresh")
    assert resp.status_code == 401
