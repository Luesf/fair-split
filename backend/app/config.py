from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

# Local development reads the repository's .env file. In production there is no file
# and every value comes from real environment variables (Twelve-Factor, factor III).
_ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=_ENV_FILE, extra="ignore")

    database_url: str

    # Receipt extraction (ARCHITECTURE.md section 13). "fake" needs no API key and costs
    # nothing; it is the default so that no test or CI run can call Claude by accident.
    ai_extractor: Literal["fake", "claude"] = "fake"
    anthropic_api_key: SecretStr | None = None
    extraction_model: str = "claude-haiku-5-5"
    extraction_per_ip_per_hour: int = 10
    extraction_daily_cap: int = 200


@lru_cache
def get_settings() -> Settings:
    # Values come from the environment; a missing DATABASE_URL fails here at startup.
    return Settings()
