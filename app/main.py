from fastapi import FastAPI
from contextlib import asynccontextmanager

from app.utils.db import backend, frontend
from .schemas.status import SuccessMsg
from .controllers.auth import CurrentUser
import uvicorn

# -----------------------------
# FastAPI app + dependencies
# -----------------------------
@asynccontextmanager
async def lifespan(app: FastAPI):
    backend.init()
    frontend.init()
    yield
    backend.engine.dispose() if backend.engine else None
    frontend.engine.dispose() if frontend.engine else None
    print("Closing FastAPI Application.")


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

    
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)