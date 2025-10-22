from functools import lru_cache
from pathlib import Path
from typing import Annotated
from fastapi import Depends
from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
from os import getenv
from datetime import timedelta


class ConfigError(Exception):
    pass


class LogLevel:
    
    @classmethod
    def notset(cls):
        return 10
    
    

# --- Bootloader: load files in ascending priority, then env vars win ---

PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Load base defaults first (low priority)
load_dotenv(PROJECT_ROOT / ".env", override=False)

# Optional: load per-environment file (still lower than real env vars)
# e.g. APP_ENV=staging -> env/.env.staging
# If not present, it's simply skipped.
app_env = getenv("APP_ENV", "dev")
load_dotenv(PROJECT_ROOT / "env" / f".env.{app_env}", override=False)

# Load personal/local overrides (higher than the two above, still below real env)
load_dotenv(PROJECT_ROOT / ".env.local", override=True)


# --- Settings ---


class Settings(BaseSettings):
    # App
    app_env: str = Field(default=app_env)
    debug: bool = Field(default=False)
    log_level: int = int(getenv("LOG_LEVEL", 30))

    # Database(s)
    backend_url: str = getenv("DATABASE_URL", "sqlite:///data.db")

    # JSON Web Token (JWT) Encryption and Config
    if not (_secret_key := getenv("JWT_SECRET_KEY")):
        raise ConfigError("No encryption key set, app will not continue.")
    else:
        jwt_secret_key: str = _secret_key

    jwt_algorithm: str = getenv("ALGORITHM", "HS256")
    jwt_expire_min: float = float(getenv("ACCESS_TOKEN_EXPIRE_MINUTES", 15.0))
    
    
    if not (_refresh_secret := getenv("REFRESH_TOKEN_SECRET_KEY")):
        raise ConfigError("No refresh token secret key set. App will not continue.")
    else:
        refresh_secret_key: str = _refresh_secret

    refresh_expire_days: float = float(getenv("REFRESH_TOKEN_EXPIRE_DAYS", 7.0))

    model_config = SettingsConfigDict(
        # Optional: prefix for env var names if you want (e.g., APP_DEBUG)
        # env_prefix="",
        # You can also permit secret file loading if you later use Docker/K8s secrets:
        # secrets_dir="/run/secrets",
        extra="ignore",
        case_sensitive=False,
    )

    @property
    def token_expire(self) -> timedelta:
        return timedelta(minutes=self.jwt_expire_min)

    @property
    def refresh_expire(self) -> timedelta:
        return timedelta(days=self.refresh_expire_days)


@lru_cache
def get_settings() -> Settings:
    # Instantiation reads from real env vars first, then any values from .env files already loaded
    return Settings()  # type: ignore[arg-type]


Env = Annotated[Settings, Depends(get_settings)]
