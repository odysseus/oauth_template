from pydantic import BaseModel


class BearerToken(BaseModel):
    access_token: str 
    token_type: str = "Bearer"


class TokenData(BaseModel):
    username: str