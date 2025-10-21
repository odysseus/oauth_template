import jwt

from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from fastapi import HTTPException, status, Depends
from typing import Annotated, Set
from jwt.exceptions import InvalidTokenError

from ..schemas.user import UserView
from ..schemas.auth import TokenData
from ..utils.db import DB
from ..utils.encryption import verify_password
from ..settings import Env
from ..controllers.users import from_email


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
    _token_blacklist.add(token)


def is_token_blacklisted(token: str) -> bool:
    """Check if a token is blacklisted."""
    return token in _token_blacklist


async def validate_credentials(
    form_data: OAuth2PasswordRequestForm,
    db: DB,
) -> UserView | None:
    user = db.scalar(from_email(form_data.username))
    if user and verify_password(form_data.password, user.hashed_password):
        return UserView.model_validate(user)
    return None


def decode_token(token, db: DB, env: Env) -> TokenData:
    if is_token_blacklisted(token):
        print("This token has been blacklisted!")  # debug
        raise CredentialsException
    try:
        payload = jwt.decode(
            jwt=token,
            key=env.jwt_secret_key,
            algorithms=[env.jwt_algorithm],
        )
        username = payload.get("sub")
        if username is None:
            print("Username is none") #debug
            raise CredentialsException
        return TokenData(username=username)
    except InvalidTokenError as e:
        print(f"Invalid token: {e}") # debug
        raise CredentialsException


def token_data(token: RequestToken, db: DB, env: Env) -> TokenData:
    return decode_token(token, db, env)


Token = Annotated[TokenData, Depends(token_data)]


async def get_current_user(token: Token, db: DB) -> UserView:
    if user := db.scalar(from_email(token.username)):
        return UserView.model_validate(user)
    else:
        print("User did not validate") # debug
        raise CredentialsException


CurrentUser = Annotated[UserView, Depends(get_current_user)]
