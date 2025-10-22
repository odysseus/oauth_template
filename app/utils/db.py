from sqlalchemy import create_engine, Engine
from sqlalchemy.orm import sessionmaker, Session
from typing import Annotated, Callable, AsyncGenerator, Any
from fastapi import Depends

from ..models.backend import BackendBase
from ..settings import get_settings, Settings
from contextlib import asynccontextmanager, AbstractAsyncContextManager
from dataclasses import dataclass


class DatabaseNotConnectedError(Exception):
    pass


@dataclass
class DBConfigSQLite:
    engine: Engine | None = None
    sessionmaker: Callable[[], Session] | None = None
    env: Settings | None = None

    def __enter__(self):
        pass

    def close(self):
        self.engine.dispose() if self.engine else None
        self.sessionmaker = None 
        self.env = None
    
    @asynccontextmanager
    async def get_session(self) -> AsyncGenerator[Session, Any]:
        if not self.sessionmaker:
            raise DatabaseNotConnectedError("Run .init() first")
        else:
            db = self.sessionmaker()
            try:
                yield db
            finally:
                db.close()


@dataclass
class AppDB(DBConfigSQLite):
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


app_db = AppDB()

def get_db() -> Callable[[], AbstractAsyncContextManager[Session, Any]]:
    return app_db.get_session


# -----------------------------
# Dependency declarations
# -----------------------------

DB = Annotated[Session, Depends(get_db)]
