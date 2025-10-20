import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool
from typing import Generator, Any

from app.main import app
from app.utils.db import get_db
from app.models.backend import Base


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
    Base.metadata.create_all(bind=engine)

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

    
def password_form(user: dict) -> dict:
    return {"grant_type": "password", "scope": "read write"} | user


@pytest.fixture()
def user_client(
    client: TestClient,
    default_user: dict
) -> TestClient:
    client.post("/users/new", json=default_user)
    client.post("/login", data=password_form(default_user))

    return client