import logging
import sys

from fastapi import APIRouter, Depends, Response
from fastapi.security import OAuth2PasswordRequestForm
from typing import Annotated

from ..utils.db import DB
from ..controllers.auth import (
    validate_credentials,
    CredentialsException,
    blacklist_token,
    RequestToken,
    DecodedToken,
    put_session,
    del_session,
)
from ..schemas.auth import BearerToken
from ..utils.encryption import make_access_token, make_refresh_token
from ..settings import Env
from ..schemas.status import SuccessMsg
from ..settings import Settings

auth = APIRouter(tags=["auth"])

logger = logging.getLogger(__name__)
logger.setLevel(Settings().log_level)
stream_handler = logging.StreamHandler(stream=sys.stdout)
logger.addHandler(stream_handler)

LoginCredentials = Annotated[OAuth2PasswordRequestForm, Depends()]


@auth.post("/login")
async def login(form_data: LoginCredentials, db: DB, env: Env, response: Response):
    if user := await validate_credentials(form_data, db):
        logger.debug(f"Validated user {user.email}")
        token = make_access_token(sub=user.email, env=env)
        session_id, refresh_token = make_refresh_token(user.email, env)

        response.set_cookie(
            key="refresh_token",
            value=refresh_token,
            httponly=True,
            secure=True,
            samesite="strict",
            path="/refresh",
        )

        put_session(session_id, refresh_token)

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
