from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from typing import Any, Annotated

from ..utils.db import DB
from ..schemas.auth import LoginCredentials, AuthTokenReturn
from ..controllers.auth import validate_credentials

auth = APIRouter(tags=["auth"])


@auth.post("/login")
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: DB,
):
    if user := await validate_credentials(form_data, db):
        return AuthTokenReturn(user.email)
    else:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Incorrect username or password",
        )
