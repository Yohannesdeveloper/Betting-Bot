from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings loaded from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_WEBHOOK_SECRET: str = ""
    SUPABASE_URL: str = ""
    SUPABASE_SERVICE_ROLE_KEY: str = ""
    SUPABASE_ANON_KEY: str = ""
    SUPABASE_JWT_SECRET: str = ""
    CRON_JOB_SECRET: str = ""
    BACKEND_URL: str = "http://localhost:8000"
    FRONTEND_URL: str = "http://localhost:3000"
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"
    TIMEZONE: str = "Africa/Addis_Ababa"
    ENABLE_BOT_POLLING: bool = False
    RATE_LIMIT_PER_MINUTE: int = 120

    @property
    def cors_origins(self) -> list[str]:
        origins = [self.FRONTEND_URL] if self.FRONTEND_URL else []
        if self.ENVIRONMENT == "development" and "http://localhost:3000" not in origins:
            origins.append("http://localhost:3000")
        return origins


@lru_cache
def get_settings() -> Settings:
    """Return cached Settings instance."""
    return Settings()
