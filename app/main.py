import logging
import sys

from fastapi import FastAPI
from contextlib import asynccontextmanager

from app.utils.db import app_db
from .settings import Settings


logger = logging.getLogger(__name__)
logger.setLevel(Settings().log_level)
stream_handler = logging.StreamHandler(stream=sys.stdout)
logger.addHandler(stream_handler)

# -----------------------------
# FastAPI app + dependencies
# -----------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    app_db.init()
    yield
    app_db.close()
    logger.debug("Closing FastAPI application.")


app = FastAPI(
    title="FastAPI OAuth Template",
    lifespan=lifespan,
)


# -----------------------------
# Routers
# -----------------------------
from .routers.auth import auth as auth_router  # noqa: E402
from .routers.users import users as users_router  # noqa: E402

app.include_router(auth_router)
app.include_router(users_router)
