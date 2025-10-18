from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from typing import Annotated

from ..utils.db import DB
from ..controllers.auth import (
    validate_credentials,
    CredentialsException,
    create_access_token,
)
from ..schemas.auth import Token, TokenData

auth = APIRouter(tags=["auth"])


LoginCredentials = Annotated[OAuth2PasswordRequestForm, Depends()]


@auth.post("/login")
async def login(form_data: LoginCredentials, db: DB):
    if user := await validate_credentials(form_data, db):
        token = create_access_token(data={"sub": user.email})
        return Token(access_token=token)
    else:
        raise CredentialsException
