from sqlalchemy import select, Select
from sqlalchemy.orm import Session
from fastapi import Depends

from ..utils.db import get_db
from ..models.backend import User 
from ..schemas.user import UserView


def from_email(email: str) -> Select :
    return select(User).where(User.email == email)
