from sqlalchemy import create_engine, Engine
from sqlalchemy.orm import sessionmaker, Session
from typing import Iterator, Annotated, Callable
from fastapi import Depends

from ..models.backend import BackendBase
from ..models.frontend import FrontendBase
from ..settings import get_settings, Settings
from contextlib import asynccontextmanager
from dataclasses import dataclass


class DatabaseNotConnectedError(Exception):
    pass


@dataclass
class DBConfigSQLite:
    engine: Engine | None = None
    sessionmaker: Callable | None = None
    env: Settings | None = None

    def __enter__(self):
        pass

    def close(self):
        self.engine.dispose() if self.engine else None
        self.sessionmaker = None 
        self.env = None
    
    @asynccontextmanager
    async def get_session(self):
        if not self.sessionmaker:
            raise DatabaseNotConnectedError("Run .init() first")
        else:
            db = self.sessionmaker()
            try:
                yield db
            finally:
                db.close()


@dataclass
class BackendDB(DBConfigSQLite):
    def init(self):
        self.env = get_settings()
        self.engine = create_engine(
            self.env.backend_url,
            connect_args={"check_same_thread": False},
        )
        self.sessionmaker = sessionmaker(
            bind=self.engine,
            autoflush=False,
            autocommit=False,
        )
        BackendBase.metadata.create_all(bind=self.engine)


@dataclass
class FrontendDB(DBConfigSQLite):
    def init(self):
        self.env = get_settings()
        self.engine = create_engine(
            self.env.cache_url,
            connect_args={"check_same_thread": False},
        )
        self.sessionmaker = sessionmaker(
            bind=self.engine,
            autoflush=False,
            autocommit=False,
        )
        FrontendBase.metadata.create_all(bind=self.engine)


backend = BackendDB()
frontend = FrontendDB()


async def get_db() -> Iterator[Session]:
    async with backend.get_session() as session:
        return session


async def get_cache() -> Iterator[Session]:
    async with frontend.get_session() as session:
        return session


# -----------------------------
# Dependency declarations
# -----------------------------

DB = Annotated[Session, Depends(get_db)]
Cache = Annotated[Session, Depends(get_cache)]
