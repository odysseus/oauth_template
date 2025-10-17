from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from sqlalchemy import select

from ..schemas.user import UserView
from ..schemas.auth import LoginCredentials
from ..utils.db import DB
from ..models.backend import User
from ..utils.encryption import verify_password


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


async def validate_credentials(
    form_data: OAuth2PasswordRequestForm,
    db: DB,
) -> UserView | None:
    user = db.scalar(select(User).where(User.email == form_data.username))
    if user and verify_password(form_data.password, user.hashed_password):
        return UserView.model_validate(user)
    return None
