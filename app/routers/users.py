from typing import List
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from ..utils.db import DB
from ..models.backend import User
from ..schemas.user import UserCreate, UserView
from ..utils.encryption import hash_password
from ..schemas.status import SuccessMsg
from ..controllers.auth import CurrentUser

users = APIRouter(prefix="/users", tags=["users"])


@users.post("/new", status_code=status.HTTP_201_CREATED)
async def create_user(newuser: UserCreate, db: DB) -> SuccessMsg:
    # check for duplicate email
    exists = db.scalar(select(User).where(User.email == newuser.email))
    if exists:
        raise HTTPException(status_code=409, detail="Email already exists")

    user = User(
        email=newuser.email,
        username=newuser.name,
        hashed_password=hash_password(newuser.password),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return SuccessMsg("User created!", UserView.model_validate(user))


@users.get("/")
async def list_users(db: DB) -> List[UserView]:
    users = db.scalars(select(User).order_by(User.id)).all()
    return [UserView.model_validate(u) for u in users]


@users.get("/me")
async def me_page(user: CurrentUser) -> UserView:
    return user


@users.get("/{user_id}")
async def get_user(user_id: int, db: DB) -> UserView:
    user = db.get(User, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return UserView.model_validate(user)


@users.delete("/{user_id}")
async def delete_user(user_id: int, db: DB, user: CurrentUser) -> SuccessMsg:
    if not user.id == user_id:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "You may only delete yourself",
        )
    # user is a Pydantic UserView. Load the mapped SQLAlchemy User instance
    # and delete that so SQLAlchemy has a mapped object to remove.
    db_user = db.get(User, user_id)
    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")

    db.delete(db_user)
    db.flush()
    db.commit()
    return SuccessMsg("User deleted.")

    