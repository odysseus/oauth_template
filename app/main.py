from fastapi import FastAPI
from fastapi.security import OAuth2PasswordBearer
from contextlib import asynccontextmanager

from app.utils.db import init_db
from .schemas.status import Message, SuccessMsg, FailMsg
from .controllers.auth import CurrentUser


# -----------------------------
# FastAPI app + dependencies
# -----------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield
    print("Goodbye!")


app = FastAPI(
    title="FastAPI OAuth Template",
    lifespan=lifespan,
)

# -----------------------------
# Security
# -----------------------------
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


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