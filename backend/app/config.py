from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# Local development reads the repository's .env file. In production there is no file
# and every value comes from real environment variables (Twelve-Factor, factor III).
_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=_ENV_FILE, extra="ignore")

    database_url: str


@lru_cache
def get_settings() -> Settings:
    # Values come from the environment; a missing DATABASE_URL fails here at startup.
    return Settings()
