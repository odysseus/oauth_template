import jwt
import logging
import sys
import uuid

from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from fastapi import HTTPException, status, Depends, Cookie, Response
from typing import Annotated, Set, Any
from jwt.exceptions import InvalidTokenError, ExpiredSignatureError
from datetime import datetime, timezone

from ..schemas.user import UserView
from ..schemas.auth import TokenData, BearerToken
from ..utils.db import DB
from ..utils.encryption import verify_password, decode_access, decode_refresh, make_access_token, make_refresh_token
from ..settings import Env, Settings
from ..controllers.users import from_email


logger = logging.getLogger(__name__)
logger.setLevel(Settings().log_level)
stream_handler = logging.StreamHandler(stream=sys.stdout)
logger.addHandler(stream_handler)

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

CredentialsException = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Could not validate credentials",
    headers={"WWW-Authenticate": "Bearer"},
)

TokenExpiredException = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Access token has expired.",
)

RequestToken = Annotated[str, Depends(oauth2_scheme)]


# Simple in-memory token blacklist
# In production, use Redis/memcached for distributed environments
MemCache: dict[str, Any] = dict[str, Any]()


def now() -> datetime:
    return datetime.now(timezone.utc)


def blacklist() -> Set[str]:
    """Initializes MemCache token blacklist and adds type hints.

    Returns:
        Set[str]: The token blacklist
    """
    if "blacklist" not in MemCache:
        MemCache["blacklist"] = set()
    return MemCache["blacklist"]


def blacklist_token(token: str) -> None:
    """Add a token to the blacklist."""
    logger.debug(f"Adding f{token[:20]}... to the blacklist")
    blacklist().add(token)


def is_token_blacklisted(token: str) -> bool:
    """Check if a token is blacklisted."""
    logger.debug(f"Checking blacklist for token {token[:20]}...")
    return token in blacklist()


def sessions() -> dict[str, UserView]:
    if "sessions" not in MemCache:
        MemCache["sessions"] = dict[str, UserView]()
    return MemCache["sessions"]


def put_session(key: str, value: Any) -> None:
    sessions()[key] = value


def del_session(key: str, sessions: dict[str, Any] = sessions()) -> None:
    if key in sessions:
        del sessions[key]


async def validate_credentials(
    form_data: OAuth2PasswordRequestForm,
    db: DB,
) -> UserView | None:
    """Validates credentials and returns associated user.

    ### Args:
        form_data (OAuth2PasswordRequestForm): OAuth form data containing `username` and `password`
        db (Session): Database containing user information.

    ### Returns:
        UserView | None: If user exists return the user, otherwise None.
    """
    logger.debug(f"Validating credentials for {form_data.username}")
    user = db.scalar(from_email(form_data.username))
    if user and verify_password(form_data.password, user.hashed_password):
        return UserView.model_validate(user)
    return None


def set_refresh_token(response: Response, refresh_token: str):
    response.set_cookie(
        key="refresh_token",
        value=refresh_token,
        httponly=True,
        secure=True,
        samesite="strict",
        path="/auth",
    )


def decode_token(
    token: RequestToken, env: Env, refresh_token: str = Cookie(None)
) -> TokenData:
    """Returns data from a JWT token

    ### Args:
        token (str): The encrypted JWT request token string
        env (Settings): Environment variables and settings

    ### Raises:
        CredentialsException: When token is blacklisted (logged out)
        InvalidTokenError: When the token does not correctly parse

    ### Returns:
        TokenData: An object containing decoded JWT token data.

    ### Notes:
        - Does not need database access to verify token.
    """
    logger.debug(f"Decoding token {token[:20]}...")
    if is_token_blacklisted(token):
        logger.warning("This token has been blacklisted!")
        raise CredentialsException

    try:
        payload = decode_access(token, env)

        return TokenData(username=payload["sub"])
    except ExpiredSignatureError:
        logger.warning("Access token has expired.")
        raise TokenExpiredException


DecodedToken = Annotated[TokenData, Depends(decode_token)]


def get_user_session(
    token: RequestToken, db: DB, env: Env, refresh_token: str = Cookie(None)
) -> TokenData:
    try:
        return decode_token(token, env)
    except InvalidTokenError as e:
        # Token is either expired or invalid
        # TODO: Refresh tokens would trigger another authentication here.
        logger.warning(f"The refresh token value is: {refresh_token}")
        logger.warning(f"Invalid token: {e}")
        raise CredentialsException


UserSessionToken = Annotated[TokenData, Depends(get_user_session)]


async def get_current_user(token: DecodedToken, db: DB) -> UserView:
    logger.debug(f"Getting current user for {token.username}")
    if user := db.scalar(from_email(token.username)):
        return UserView.model_validate(user)
    else:
        logger.warning(f"User {token.username} did not validate")
        raise CredentialsException


CurrentUser = Annotated[UserView, Depends(get_current_user)]
