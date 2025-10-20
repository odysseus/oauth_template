from sqlalchemy import select, Select

from ..models.backend import User 


def from_email(email: str) -> Select :
    return select(User).where(User.email == email)
