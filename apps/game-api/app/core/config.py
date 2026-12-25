"""Configuration from LQ_* environment variables."""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# apps/game-api/app/core/config.py -> repository root is parents[4]
REPO_ROOT = Path(__file__).resolve().parents[4]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="LQ_", env_file=".env", extra="ignore")

    app_name: str = "LifeQuest Game API"
    api_version: str = "0.1.0"
    environment: str = "local"  # local | test | integration | staging | production

    database_url: str = "sqlite:///./lifequest.db"
    secret_key: str = ""
    parent_token_minutes: int = 480
    child_token_minutes: int = 240
    login_rate_limit_per_minute: int = 10

    content_dir: str = str(REPO_ROOT / "content" / "packs")
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    # Child safety defaults. Parents can lower limits; these are the ceilings.
    default_daily_limit_minutes: int = 30
    max_daily_limit_minutes: int = 120

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
