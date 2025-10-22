import jwt
import uuid

from pwdlib import PasswordHash
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Tuple
from secrets import token_hex
from jwt.exceptions import InvalidTokenError

from ..settings import Env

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


def now() -> datetime:
    return datetime.now(timezone.utc)


def make_access_token(
    sub: str, env: Env, extra_claims: Dict[str, Any] | None = None
) -> str:
    claims = {
        "salt": token_hex(2),
        "sub": sub,
        "type": "access",
        "iat": int(now().timestamp()),
        "exp": int((now() + env.token_expire).timestamp()),
    }
    if extra_claims:
        claims.update(extra_claims)
    return jwt.encode(claims, env.jwt_secret_key, algorithm=env.jwt_algorithm)


def decode_access(token: str, env: Env) -> Dict[str, Any]:
    claims = jwt.decode(
        token, env.jwt_secret_key, algorithms=[env.jwt_algorithm]
    )

    if "sub" not in claims or "type" not in claims:
        raise InvalidTokenError("Missing keys")
        
    if claims["type"] != "access":
        raise InvalidTokenError("Wrong token type")

    return claims


def make_refresh_token(sub: str, env: Env) -> str:
    # include a jti for optional rotation / revocation
    session_id = str(uuid.uuid4())
    claims = {
        "salt": token_hex(2),
        "sub": sub,
        "type": "refresh",
        "jti": session_id,
        "iat": int(now().timestamp()),
        "exp": int((now() + env.refresh_expire).timestamp()),
    }

    token = jwt.encode(claims, env.refresh_secret_key, algorithm=env.jwt_algorithm)
    return token



def decode_refresh(token: str, env: Env) -> Dict[str, Any]:
    claims = jwt.decode(
        token, env.refresh_secret_key, algorithms=[env.jwt_algorithm]
    )
    
    if "sub" not in claims or "type" not in claims:
        raise InvalidTokenError("Missing keys in refresh token.")
    
    if claims.get("type") != "refresh":
        raise InvalidTokenError("Wrong token type")

    return claims
