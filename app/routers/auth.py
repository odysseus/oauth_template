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
    remove_refresh_token,
)
from ..schemas.auth import BearerToken
from ..utils.encryption import make_access_token, make_refresh_token, decode_refresh
from ..settings import Env
from ..schemas.status import SuccessMsg
from ..settings import Settings
from ..controllers.users import from_email

auth = APIRouter(prefix="/auth", tags=["auth"])

logger = logging.getLogger(__name__)
logger.setLevel(Settings().log_level)
stream_handler = logging.StreamHandler(stream=sys.stdout)
logger.addHandler(stream_handler)

LoginCredentials = Annotated[OAuth2PasswordRequestForm, Depends()]


@auth.post("/login")
async def login(form_data: LoginCredentials, db: DB, env: Env, response: Response):
    logger.debug(f"POST /login: {form_data.username} attempting to authenticate.")
    if user := await validate_credentials(form_data, db):
        logger.debug(f"POST /login: Validated user {user.email}, sending token and refresh cookie.")
        access_token = make_access_token(sub=user.email, env=env)
        refresh_token = make_refresh_token(user.email, env)

        set_refresh_token(response, refresh_token)
        put_session(refresh_token, user.email)

        logger.debug(f"POST /login: Sending access token {access_token[-20:]} for {user.email}")
        return BearerToken(access_token=access_token)
    else:
        raise CredentialsException


@auth.post("/logout")
async def logout(
    token: RequestToken, bearer: DecodedToken, response: Response, refresh_token: str = Cookie(None)
):
    """Invalidate the current token."""
    logger.debug(f"POST /logout: Logging out user {bearer.username}")
    
    if token:
        logger.debug("POST /logout: Access token exists, blacklisting.")
        blacklist_token(token)
    
    # Always attempt to remove the refresh cookie on logout so the browser
    # receives the deletion header regardless of whether the cookie was sent
    # with the request.
    logger.debug("POST /logout: Removing refresh cookie if present.")
    remove_refresh_token(response)
    if refresh_token:
        del_session(refresh_token)

    return SuccessMsg(f"POST /logout: {bearer.username} Logged out successfully")


@auth.post("/refresh")
async def refresh(db: DB, env: Env, response: Response, refresh_token: str = Cookie(None)):
    logger.debug("POST /refresh: Checking for refresh token...")
    if refresh_token:
        logger.debug("POST /refresh: Refresh token exists. Decoding...")
        try:
            payload = decode_refresh(refresh_token, env)
            if user := db.scalar(from_email(payload["sub"])):
                logger.debug("POST /refresh: Token decoded, user found. Sending new token and refresh...")
                token = make_access_token(sub=user.email, env=env)
                new_refresh_token = make_refresh_token(user.email, env)

                logger.debug(f"POST /refresh: Rotating refresh token {refresh_token[-20:]} to {new_refresh_token[-20:]}")
                set_refresh_token(response, new_refresh_token)
                del_session(refresh_token)
                put_session(new_refresh_token, user.email)

                return BearerToken(access_token=token)
        except ExpiredSignatureError as e:
            logger.debug(f"POST /refresh: Refresh token is expired, {e}")
            raise CredentialsException
        except InvalidTokenError as e:
            logger.debug(f"POST /refresh: Refresh token is invalid, {e}")
            raise CredentialsException
    else:
        logger.debug("POST /refresh: No refresh token set.")
        raise CredentialsException


@auth.get("/secret")
async def auth_route(token: DecodedToken):
    return SuccessMsg(f"You are authenticated, {token.username}.")
