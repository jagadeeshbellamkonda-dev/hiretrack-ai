"""All settings come from environment variables or the .env file."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # No default on purpose: the app refuses to start without a real secret.
    jwt_secret: str = Field(min_length=32)
    access_token_minutes: int = 60 * 24
    database_url: str = "sqlite:///./hiretrack.db"


@lru_cache
def get_settings() -> Settings:
    return Settings()
