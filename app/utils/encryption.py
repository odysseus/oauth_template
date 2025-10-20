import jwt

from pwdlib import PasswordHash
from datetime import datetime, timedelta
from ..settings import Env
from typing import Any


password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)


def get_expiration(expires_delta: timedelta | None, env: Env) -> datetime:
    if expires_delta:
        return datetime.now() + expires_delta
    else:
        return datetime.now() + timedelta(minutes=env.jwt_expire_min)


def add_expiration(
    data: dict,
    env: Env,
    expires_delta: timedelta | None,
) -> dict[str, Any]:
    return data | {"exp": get_expiration(expires_delta, env)}


def create_access_token(
    data: dict[str, Any],
    env: Env,
    expires_delta: timedelta | None = None,
) -> str:
    to_encode = add_expiration(data, env, expires_delta)
    encoded_jwt = jwt.encode(
        to_encode,
        env.jwt_secret_key,
        algorithm=env.jwt_algorithm,
    )
    return encoded_jwt
