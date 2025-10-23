import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from typing import Generator, Any

from app.main import app
from app.utils.db import get_db
from app.models.backend import BackendBase


@pytest.fixture()
def client() -> Generator[TestClient, Any]:
    # Use a shared in-memory SQLite database across connections. Using
    # StaticPool and check_same_thread=False ensures the same in-memory
    # DB is used for all connections created by the engine/sessions.
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    TestingSessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)

    # Create tables in the test database (on the shared in-memory engine)
    BackendBase.metadata.create_all(bind=engine)

    # Dependency override to use the testing session
    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    # Set the override before starting the TestClient so the app uses the
    # testing sessions during requests and startup/shutdown.
    app.dependency_overrides[get_db] = override_get_db

    with TestClient(app) as c:
        yield c

    # cleanup override
    app.dependency_overrides.pop(get_db, None)

    # dispose of the engine to ensure any pooled sqlite3 connections are closed
    # needed during testing as the tests create multiple engines
    engine.dispose()


def user_gen() -> Generator[dict, Any]:
    for n in range(1000):
        yield {
            "email": f"foo{n}@example.com",
            "username": f"fooman{n}",
            "password": "FooP@ssword!123",
        }

        
@pytest.fixture()
def default_user() -> dict:
    return next(user_gen())

    
@pytest.fixture()
def user_client(
    client: TestClient,
    default_user: dict
) -> TestClient:
    client.post("/users/new", json=default_user)
    # create session by performing an OAuth2 login; keep using form fields
    client.post("/auth/login", data={"username": default_user["email"], "password": default_user["password"]})

    return client


def login_headers_for(client: TestClient, user: dict) -> dict:
    """Helper to login a user and return Authorization headers.

    Returns a dict suitable for passing to requests, e.g.
        headers = login_headers_for(client, user)
        client.get('/secret', headers=headers)
    """
    # Login with form data (user should already exist)
    r = client.post("/auth/login", data={"username": user["email"], "password": user["password"]})
    if r.status_code != 200:
        return {}
    token = r.json().get("access_token")
    if not token:
        return {}
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture()
def token_headers(client: TestClient):
    """Fixture that returns a callable to get headers for a given user.

    Usage in tests:
        headers = token_headers(user)
        client.get('/secret', headers=headers)
    """
    def _get(user: dict) -> dict:
        return login_headers_for(client, user)

    return _get