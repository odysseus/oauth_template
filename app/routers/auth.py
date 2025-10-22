import logging
import sys

from fastapi import APIRouter, Depends, Response, Cookie
from fastapi.security import OAuth2PasswordRequestForm
from typing import Annotated
from jwt.exceptions import ExpiredSignatureError, InvalidTokenError

from ..utils.db import DB
from ..controllers.auth import (
    validate_credentials,
    CredentialsException,
    blacklist_token,
    RequestToken,
    DecodedToken,
    put_session,
    del_session,
    set_refresh_token,
)
from ..schemas.auth import BearerToken
from ..utils.encryption import make_access_token, make_refresh_token, decode_refresh
from ..settings import Env
from ..schemas.status import SuccessMsg
from ..settings import Settings
from ..controllers.users import from_email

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
        access_token = make_access_token(sub=user.email, env=env)
        refresh_token = make_refresh_token(user.email, env)

        logger.debug(f"Setting refresh token {refresh_token[:20]}...")
        set_refresh_token(response, refresh_token)

        logger.debug(f"Adding session for {refresh_token[:20]}...")
        put_session(refresh_token, user.email)

        logger.debug(f"Returning access token {access_token[:20]}...")
        return BearerToken(access_token=access_token)
    else:
        raise CredentialsException


@auth.post("/logout")
async def logout(
    token: RequestToken, bearer: DecodedToken, response: Response, refresh_token: str = Cookie(None)
):
    """Invalidate the current token."""
    logger.debug(f"Logging out user {bearer.username}")
    
    if token:
        logger.debug(f"Blacklisting token {token[:20]}...")
        blacklist_token(token)
    
    if refresh_token:
        logger.debug("Deleting cookie")
        response.delete_cookie("refresh_token")
        logger.debug(f"Deleting session {refresh_token[:20]}...")
        del_session(refresh_token)

    return SuccessMsg("Logged out successfully")


@auth.post("/refresh")
async def refresh(db: DB, env: Env, response: Response, refresh_token: str = Cookie(None)):
    if refresh_token:
        try:
            payload = decode_refresh(refresh_token, env)
            if user := db.scalar(from_email(payload["sub"])):
                token = make_access_token(sub=user.email, env=env)
                refresh_token = make_refresh_token(user.email, env)

                logger.debug(f"Rotating refresh token {refresh_token[:20]}...")
                set_refresh_token(response, refresh_token)

                logger.debug(f"Adding session for {refresh_token[:20]}...")
                put_session(refresh_token, user.email)

                return BearerToken(access_token=token)
        except ExpiredSignatureError as e:
            logger.debug(f"Refresh token is expired: {e}")
            raise CredentialsException
        except InvalidTokenError as e:
            logger.debug(f"Refresh token is invalid: {e}")
            logger.debug(f"Refresh token is: {refresh_token}")
            raise CredentialsException
    else:
        logger.debug("No refresh token set.")
        raise CredentialsException


@auth.get("/")
async def home():
    return SuccessMsg("Welcome!")


@auth.get("/secret")
async def auth_route(token: DecodedToken):
    return SuccessMsg(f"You are authenticated, {token.username}.")
