import jwt

from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from fastapi import HTTPException, status, Depends
from sqlalchemy import select
from typing import Annotated
from datetime import datetime, timedelta
from jwt.exceptions import InvalidTokenError

from ..schemas.user import UserView
from ..schemas.auth import TokenData
from ..utils.db import DB
from ..models.backend import User
from ..utils.encryption import verify_password


# Obviously don't put this here in production
SECRET_KEY = "2d862c87144070509da93642484da8819efe8c7ef9cd0f8377c814f8bad7a5d5"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 23040


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

CredentialsException = HTTPException(
    status_code=status.HTTP_401_UNAUTHORIZED,
    detail="Could not validate credentials",
    headers={"WWW-Authenticate": "Bearer"},
)

RequestToken = Annotated[str, Depends(oauth2_scheme)]


async def validate_credentials(
    form_data: OAuth2PasswordRequestForm,
    db: DB,
) -> UserView | None:
    user = db.scalar(select(User).where(User.email == form_data.username))
    if user and verify_password(form_data.password, user.hashed_password):
        return UserView.model_validate(user)
    return None


async def decode_token(token, db: DB) -> UserView | None:
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        if username is None:
            raise CredentialsException
        token_data = TokenData(username=username)
    except InvalidTokenError:
        raise CredentialsException

    if user := db.scalar(select(User).where(User.email == token_data.username)):
        return UserView.model_validate(user)
    else:
        raise CredentialsException


async def get_current_user(token: RequestToken, db: DB):
    if user := await decode_token(token, db):
        return user
    else:
        raise CredentialsException


CurrentUser = Annotated[UserView, Depends(get_current_user)]


def create_access_token(
    data: dict,
    expires_delta: timedelta | None = None,
) -> str:
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now() + expires_delta
    else:
        expire = datetime.now() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt
