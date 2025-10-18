from fastapi.testclient import TestClient
from fastapi import status

from .conftest import user_gen


def test_create_user(client: TestClient):
    payload = {"email": "alice@example.com", "username": "alice", "password": "secret"}
    r = client.post("/users/new", json=payload)
    assert r.status_code == 201
    assert r.json()["status"] == "success"
    
    data = r.json()["payload"]
    assert data["email"] == payload["email"]
    assert data["username"] == payload["username"]
    assert "id" in data


def test_duplicate_email(client: TestClient):
    payload = {"email": "bob@example.com", "username": "bob", "password": "secret"}
    r1 = client.post("/users/new", json=payload)
    assert r1.status_code == 201
    r2 = client.post("/users/new", json=payload)
    assert r2.status_code == 409


def test_list_and_get_user(client: TestClient):
    # Create two users
    ugen = user_gen()
    user = next(ugen)
    client.post("/users/new", json=user)
    client.post("/users/new", json=next(ugen))
    client.post("/login", json=user)

    r = client.get("/users")
    assert r.status_code == 200
    data = r.json()
    assert isinstance(data, list)
    assert len(data) == 2

    # get first user
    user0 = data[0]
    uid = user0["id"]
    gr = client.get(f"/users/{uid}")
    assert gr.status_code == 200
    gd = gr.json()
    assert gd["email"] == user0["email"]


def test_get_user_not_found(user_client: TestClient):
    r = user_client.get("/users/999")
    assert r.status_code == 404


def test_delete_user(client: TestClient, default_user: dict):
    """Deleting yourself should work"""
    r = client.post("/users/new", json=default_user)
    assert r.status_code == 201
    uid = r.json()["payload"]["id"]

    r = client.post("/login", json=default_user)
    assert r.status_code == 200

    dr = client.delete(f"/users/{uid}")
    assert dr.status_code == 200
    assert dr.json().get("status") == "success"

    # now it should be gone
    gr = client.get(f"/users/{uid}")
    assert gr.status_code == status.HTTP_404_NOT_FOUND

    # we should not be able to access restricted routes
    r = client.get("/secret")
    assert r.status_code == status.HTTP_401_UNAUTHORIZED


def test_delete_other_user(client: TestClient):
    """Users should not be able to delete a user other than themselves"""
    ugen = user_gen()
    u1 = next(ugen)
    u2 = next(ugen)
    
    r = client.post("/users/new", json=u1)
    assert r.status_code == 201
    r = client.post("/users/new", json=u2)
    assert r.status_code == 201
    uid = r.json()["id"]
    
    r = client.post("/login", json=u1)
    assert r.status_code == 200
    
    r = client.get(f"/users/{uid}")
    assert r.status_code == 200
    
    r = client.delete(f"/users/{uid}")
    assert r.status_code == 401
    
    
