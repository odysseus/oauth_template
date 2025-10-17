from pydantic import BaseModel, EmailStr
from dataclasses import dataclass

# -----------------------------
# Pydantic schemas (v2)
# -----------------------------


@dataclass
class LoginCredentials:
    email: EmailStr
    password: str
    

@dataclass
class AuthTokenReturn:
    access_token: str
    token_type: str = "bearer"