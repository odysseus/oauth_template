
from datetime import datetime
from sqlalchemy import String, func, UniqueConstraint, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


# -----------------------------
# SQLAlchemy setup (SQLite file)
# -----------------------------

class FrontendBase(DeclarativeBase):
    pass


class User(FrontendBase):
    __tablename__ = "sessions"
    __table_args__ = (UniqueConstraint("email", name="uq_sessions_email"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    token: Mapped[Text] = mapped_column(Text, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        server_default=func.current_timestamp(), nullable=False
    )
