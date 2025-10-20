from datetime import datetime
from sqlalchemy import String, func, UniqueConstraint, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


# -----------------------------
# SQLAlchemy setup (SQLite file)
# -----------------------------

class BackendBase(DeclarativeBase):
    pass


class User(BackendBase):
    __tablename__ = "users"
    __table_args__ = (UniqueConstraint("email", name="uq_users_email"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    username: Mapped[str] = mapped_column(String(255), nullable=False)
    # Argon2 hashes can be longer than 255 chars, use Text to be safe.
    hashed_password: Mapped[str] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        server_default=func.current_timestamp(), nullable=False
    )
