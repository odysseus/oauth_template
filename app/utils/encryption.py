"""Password hashing utilities using passlib."""

from passlib.context import CryptContext

# Use Argon2id (via passlib) — memory-hard and recommended for new systems.
# These are  reasonable defaults; tune these values for your
# environment (memory_cost in KiB, time_cost, parallelism).
pwd_context = CryptContext(
    schemes=["argon2"],
    deprecated="auto",
    argon2__memory_cost=65536,  # 64 MiB
    argon2__time_cost=3,
    argon2__parallelism=1,
    argon2__type="id",
)


def hash_password(password: str) -> str:
    """Hash a plaintext password.

    Args:
        password: The plaintext password to hash.

    Returns:
        A string containing the hashed password (including salt and scheme).
    """
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored hash.

    Returns True if the password matches, False otherwise.
    """
    return pwd_context.verify(plain_password, hashed_password)

