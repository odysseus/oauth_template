import jwt

from pwdlib import PasswordHash
from datetime import datetime, timedelta, timezone
from ..settings import Env
from typing import Any
from secrets import token_hex


password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return password_hash.verify(plain_password, hashed_password)


def get_expiration(expires_delta: timedelta | None, env: Env) -> int:
    """Return an integer UTC timestamp for the expiration time.

    PyJWT accepts either a datetime or a numeric timestamp for the `exp` claim,
    but using an int timestamp avoids timezone ambiguity. We use UTC explicitly.
    """
    now = datetime.now(timezone.utc)
    if expires_delta:
        exp_dt = now + expires_delta
    else:
        exp_dt = now + timedelta(minutes=env.jwt_expire_min)
    return int(exp_dt.timestamp())


def add_expiration(
    data: dict,
    env: Env,
    expires_delta: timedelta | None,
) -> dict[str, Any]:
    # Ensure `exp` is a numeric UTC timestamp to be compatible with PyJWT
    # salt is needed to prevent identical timestamps and auth info from creating 
    # identical tokens. This happens in testing and causes problems for logout/sessions.
    return data | {"exp": get_expiration(expires_delta, env), "salt": token_hex(8)}

    
def create_access_token(
    data: dict[str, Any],
    env: Env,
    expires_delta: timedelta | None = None,
) -> str:
    to_encode = add_expiration(data, env, expires_delta)
    encoded_jwt = jwt.encode(
        payload=to_encode,
        key=env.jwt_secret_key,
        algorithm=env.jwt_algorithm,
    )
    return encoded_jwt
