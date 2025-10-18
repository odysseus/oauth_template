"""Password hashing utilities using passlib."""

from pwdlib import PasswordHash
from pydantic import BaseModel, EmailStr



password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    """Hash a plaintext password.

    Args:
        password: The plaintext password to hash.

    Returns:
        A string containing the hashed password (including salt and scheme).
    """
    return password_hash.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored hash.

    Returns True if the password matches, False otherwise.
    """
    return password_hash.verify(plain_password, hashed_password)
