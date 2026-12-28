"""All settings come from environment variables or the .env file."""

from functools import lru_cache
from typing import Literal

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    # No default on purpose: the app refuses to start without a real secret.
    jwt_secret: str = Field(min_length=32)
    access_token_minutes: int = 60 * 24
    database_url: str = "sqlite:///./hiretrack.db"

    ai_provider: Literal["fake", "ollama", "claude"] = "fake"
    ai_model: str = ""  # Empty means the provider's own default.
    ollama_host: str = "http://localhost:11434"
    anthropic_api_key: SecretStr = SecretStr("")


@lru_cache
def get_settings() -> Settings:
    return Settings()
