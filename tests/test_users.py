from fastapi.testclient import TestClient
from fastapi import status

from .conftest import user_gen


def test_create_user(client: TestClient, default_user: dict):
    r = client.post("/users/new", json=default_user)
    assert r.status_code == 201
    assert r.json()["status"] == "success"
    
    data = r.json()["payload"]
    assert data["email"] == default_user["email"]
    assert data["username"] == default_user["username"]
    assert "id" in data


def test_duplicate_email(client: TestClient, default_user: dict):
    r1 = client.post("/users/new", json=default_user)
    assert r1.status_code == 201
    r2 = client.post("/users/new", json=default_user)
    assert r2.status_code == 409


def test_login(client: TestClient, default_user: dict):
    r = client.post("/users/new", json=default_user)
    assert r.status_code == 201 
    
    # OAuth2 login expects form data with 'username' and 'password'
    r = client.post("/login", data={"username": default_user["email"], "password": default_user["password"]})
    assert r.status_code == 200

def test_list_and_get_user(client: TestClient):
    # Create two users
    ugen = user_gen()
    user = next(ugen)
    client.post("/users/new", json=user)
    client.post("/users/new", json=next(ugen))
    # login with form data (username is the email)
    client.post("/login", data={"username": user["email"], "password": user["password"]})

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

    # OAuth2 login: use form data with username=email
    r = client.post("/login", data={"username": default_user["email"], "password": default_user["password"]})
    assert r.status_code == 200
    token = r.json().get("access_token")
    assert token

    headers = {"Authorization": f"Bearer {token}"}

    dr = client.delete(f"/users/{uid}", headers=headers)
    assert dr.status_code == 200
    assert dr.json().get("status") == "success"

    # now it should be gone
    gr = client.get(f"/users/{uid}")
    assert gr.status_code == status.HTTP_404_NOT_FOUND

    # we should not be able to access restricted routes without token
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
    uid = r.json()["payload"]["id"]
    
    # login as u1 using OAuth2 form fields and include token
    r = client.post("/login", data={"username": u1["email"], "password": u1["password"]})
    assert r.status_code == 200
    token = r.json().get("access_token")
    assert token
    headers = {"Authorization": f"Bearer {token}"}
    
    r = client.get(f"/users/{uid}")
    assert r.status_code == 200
    
    r = client.delete(f"/users/{uid}", headers=headers)
    assert r.status_code == 401
    
    
