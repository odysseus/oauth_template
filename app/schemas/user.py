from datetime import datetime
from pydantic import BaseModel, EmailStr, ConfigDict, Field

from ..utils.db import DB
from ..models.backend import User 
from sqlalchemy import select
from sqlalchemy.exc import NoResultFound
from fastapi import HTTPException, status

# -----------------------------
# Pydantic schemas (v2)
# -----------------------------

class UserBase(BaseModel):
    email: EmailStr
    name: str = Field(alias="username")

    # from_attributes=True is needed to convert between SQLAlchemy and Pydantic
    # it was previously known as orm_mode in Pydantic v1
    model_config = ConfigDict(from_attributes=True) 


class UserCreate(UserBase):
    password: str


class UserView(UserBase):
    id: int
    created_at: datetime 

    @classmethod
    def from_email(cls, email: EmailStr, db: DB) -> UserView:
        try:
            user = db.scalar(select(User).where(User.email == email))
            return cls.model_validate(user)
        except NoResultFound:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "User not found")


class UserFull(UserView):
    hashed_password: bytes

