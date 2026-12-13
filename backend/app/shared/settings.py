"""App settings, read from environment variables and an optional .env file."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=REPO_ROOT / ".env",
        env_ignore_empty=True,
        extra="ignore",
    )

    # Local dev default matches docker-compose.yml; override in .env for anything else.
    database_url: str = "postgresql+asyncpg://repoguide:repoguide@localhost:5433/repoguide"

    github_client_id: str = ""
    github_client_secret: str = ""
    github_webhook_secret: str = ""
    notion_token: str = ""
    anthropic_api_key: str = ""
    embeddings_api_key: str = ""


@lru_cache
def get_settings() -> Settings:
    return Settings()
