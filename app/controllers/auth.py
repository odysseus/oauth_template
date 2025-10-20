import jwt

from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from fastapi import HTTPException, status, Depends
from sqlalchemy import select
from typing import Annotated
from jwt.exceptions import InvalidTokenError

from ..schemas.user import UserView
from ..schemas.auth import TokenData
from ..utils.db import DB
from ..models.backend import User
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


async def validate_credentials(
    form_data: OAuth2PasswordRequestForm,
    db: DB,
) -> UserView | None:
    user = db.scalar(from_email(form_data.username))
    if user and verify_password(form_data.password, user.hashed_password):
        return UserView.model_validate(user)
    return None


def decode_token(token, db: DB, env: Env) -> TokenData:
    try:
        payload = jwt.decode(
            token,
            env.jwt_secret_key,
            algorithms=[env.jwt_algorithm],
        )
        username = payload.get("sub")
        if username is None:
            raise CredentialsException
        return TokenData(username=username)
    except InvalidTokenError:
        raise CredentialsException


def token_data(token: RequestToken, db: DB, env: Env) -> TokenData:
    return decode_token(token, db, env)


Token = Annotated[TokenData, Depends(token_data)]


async def get_current_user(token: Token, db: DB) -> UserView:
    if user := db.scalar(from_email(token.username)):
        return UserView.model_validate(user)
    else:
        raise CredentialsException


CurrentUser = Annotated[UserView, Depends(get_current_user)]
