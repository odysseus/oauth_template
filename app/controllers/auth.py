from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from fastapi import HTTPException, status, Depends
from sqlalchemy import select
from typing import Annotated
from dataclasses import dataclass

from ..schemas.user import UserView
from ..utils.db import DB
from ..models.backend import User
from ..utils.encryption import verify_password


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")

@dataclass
class AuthTokenReturn:
    access_token: str 
    token_type: str = "bearer"


async def validate_credentials(
    form_data: OAuth2PasswordRequestForm,
    db: DB,
) -> UserView | None:
    user = db.scalar(select(User).where(User.email == form_data.username))
    if user and verify_password(form_data.password, user.hashed_password):
        return UserView.model_validate(user)
    return None


async def decode_token(token, db: DB) -> UserView | None:
    if user := db.scalar(select(User).where(User.email == token)):
        return UserView.model_validate(user)
    else:
        return None


async def get_current_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    db: DB,
):
    if user := await decode_token(token, db):
        return user
    else:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication credentials",
            headers={"WWW-Authenticate": "Bearer"},
        )


CurrentUser = Annotated[UserView, Depends(get_current_user)]