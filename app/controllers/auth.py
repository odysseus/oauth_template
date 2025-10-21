import jwt
import logging
import sys

from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from fastapi import HTTPException, status, Depends
from typing import Annotated, Set
from jwt.exceptions import InvalidTokenError

from ..schemas.user import UserView
from ..schemas.auth import TokenData
from ..utils.db import DB
from ..utils.encryption import verify_password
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

RequestToken = Annotated[str, Depends(oauth2_scheme)]


# Simple in-memory token blacklist
# In production, use Redis/memcached for distributed environments
_token_blacklist: Set[str] = set()


def blacklist_token(token: str) -> None:
    """Add a token to the blacklist."""
    logger.debug(f"Adding f{token[:20]}... to the blacklist")
    _token_blacklist.add(token)


def is_token_blacklisted(token: str) -> bool:
    """Check if a token is blacklisted."""
    logger.debug(f"Checking blacklist for token {token[:20]}...")
    return token in _token_blacklist


async def validate_credentials(
    form_data: OAuth2PasswordRequestForm,
    db: DB,
) -> UserView | None:
    logger.debug(f"Validating credentials: {form_data}")
    user = db.scalar(from_email(form_data.username))
    if user and verify_password(form_data.password, user.hashed_password):
        return UserView.model_validate(user)
    return None


def decode_token(token, db: DB, env: Env) -> TokenData:
    logger.debug(f"Decoding token {token[:20]}...")
    if is_token_blacklisted(token):
        logger.warning("This token has been blacklisted!")
        raise CredentialsException
    try:
        payload = jwt.decode(
            jwt=token,
            key=env.jwt_secret_key,
            algorithms=[env.jwt_algorithm],
        )
        username = payload.get("sub")
        if username is None:
            logger.warning("No username found.")
            raise CredentialsException
        return TokenData(username=username)
    except InvalidTokenError as e:
        logger.warning(f"Invalid token: {e}")
        raise CredentialsException


def token_data(token: RequestToken, db: DB, env: Env) -> TokenData:
    return decode_token(token, db, env)


Token = Annotated[TokenData, Depends(token_data)]


async def get_current_user(token: Token, db: DB) -> UserView:
    logger.debug(f"Getting current user for {token.username}")
    if user := db.scalar(from_email(token.username)):
        return UserView.model_validate(user)
    else:
        logger.warning(f"User {token.username} did not validate")
        raise CredentialsException


CurrentUser = Annotated[UserView, Depends(get_current_user)]
