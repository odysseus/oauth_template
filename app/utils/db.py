from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker, Session
from typing import Iterator, Annotated
from fastapi import Depends

from ..models.backend import Base


DATABASE_URL = "sqlite:///./backend.db"

# check_same_thread=False is required for SQLite + single threaded dev server
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


def init_db():
    Base.metadata.create_all(bind=engine)


def get_db() -> Iterator[Session]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# -----------------------------
# Dependency declarations
# -----------------------------

DB = Annotated[Session, Depends(get_db)]
