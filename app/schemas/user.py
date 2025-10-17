from datetime import datetime
from pydantic import BaseModel, EmailStr, ConfigDict, Field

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


class UserFull(UserView):
    hashed_password: bytes

