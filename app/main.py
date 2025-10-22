import logging
import sys

from fastapi import FastAPI
from contextlib import asynccontextmanager

from app.utils.db import app_db
from .schemas.status import SuccessMsg
from .controllers.auth import CurrentUser
from .settings import Settings
import uvicorn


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
from .routers.auth import auth as auth_router
from .routers.users import users as users_router

app.include_router(auth_router)
app.include_router(users_router)


# -----------------------------
# Routes
# -----------------------------
@app.get("/")
async def home():
    return SuccessMsg("Welcome!")


@app.get("/secret")
async def get_secret(current_user: CurrentUser):
    return SuccessMsg("You found the secret message!")

    
# if __name__ == "__main__":
#     uvicorn.run(app, host="0.0.0.0", port=8000)