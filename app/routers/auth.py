from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from typing import Annotated

from ..utils.db import DB
from ..controllers.auth import (
    validate_credentials,
    CredentialsException,
    blacklist_token,
    RequestToken,
    CurrentUser,
    DecodedToken,
)
from ..schemas.auth import BearerToken
from ..utils.encryption import create_access_token
from ..settings import Env
from ..schemas.status import SuccessMsg

auth = APIRouter(tags=["auth"])


LoginCredentials = Annotated[OAuth2PasswordRequestForm, Depends()]


@auth.post("/login")
async def login(form_data: LoginCredentials, db: DB, env: Env):
    if user := await validate_credentials(form_data, db):
        token = create_access_token(data={"sub": user.email}, env=env)
        return BearerToken(access_token=token)
    else:
        raise CredentialsException


@auth.post("/logout")
async def logout(token: RequestToken):
    """Invalidate the current token."""
    blacklist_token(token)
    return SuccessMsg("Logged out successfully")


@auth.get("/")
async def home():
    return SuccessMsg("Welcome!")


@auth.get("/secret")
async def auth_route(token: DecodedToken):
    return SuccessMsg(f"You are authenticated, {token.username}.")
