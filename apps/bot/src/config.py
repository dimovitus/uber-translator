"""Application configuration."""

from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Telegram (not used by infrastructure layer)
    bot_token: str = Field(..., description="Telegram Bot API token")
    webhook_url: str | None = Field(default=None, description="Public webhook URL")
    webhook_path: str = Field(default="/webhook", description="Webhook path")
    webhook_secret: str | None = Field(default=None, description="Webhook secret token")

    # Server
    host: str = Field(default="0.0.0.0")
    port: int = Field(default=8080)
    env: str = Field(default="development")

    # SQLite
    database_url: str = Field(
        default="sqlite+aiosqlite:///./data/vocab_bot.db",
        description="Async SQLAlchemy database URL",
    )
    database_echo: bool = Field(default=False, description="Log SQL statements")

    # Redis (optional, use memory:// for in-process cache/FSM)
    redis_url: str = Field(default="redis://localhost:6379/0")

    # Translation
    translator_provider: str = Field(
        default="google",
        description="Active translator: google | libre | gemini | openai",
    )
    translator_timeout_sec: float = Field(default=10.0)
    translator_cache_ttl_sec: int = Field(default=86400)

    libretranslate_url: str | None = Field(default=None)
    libretranslate_api_key: str | None = Field(default=None)

    gemini_api_key: str | None = Field(default=None, description="Only for TRANSLATOR_PROVIDER=gemini")
    gemini_model: str = Field(default="gemini-2.0-flash")

    openai_api_key: str | None = Field(default=None, description="Only for TRANSLATOR_PROVIDER=openai")
    openai_model: str = Field(default="gpt-4o-mini")
    openai_base_url: str = Field(default="https://api.openai.com/v1")

    # Logging
    log_level: str = Field(default="INFO")
    log_format: str = Field(default="text", description="text | json")

    # Notifications
    notification_scheduler_interval_sec: int = Field(default=60)
    notification_reminder_window_minutes: int = Field(default=1)

    # User AI connections (keys are stored per user in the database)
    ai_timeout_sec: float = Field(default=30.0)

    @field_validator("translator_provider")
    @classmethod
    def validate_translator_provider(cls, value: str) -> str:
        normalized = value.lower()
        allowed = {"google", "libre", "gemini", "openai"}
        if normalized not in allowed:
            raise ValueError(f"translator_provider must be one of: {', '.join(sorted(allowed))}")
        return normalized

    @field_validator("log_format")
    @classmethod
    def validate_log_format(cls, value: str) -> str:
        normalized = value.lower()
        if normalized not in {"text", "json"}:
            raise ValueError("log_format must be 'text' or 'json'")
        return normalized

    @property
    def is_production(self) -> bool:
        return self.env == "production"

    @property
    def use_webhook(self) -> bool:
        return bool(self.webhook_url)

    @property
    def database_path(self) -> Path | None:
        if not self.database_url.startswith("sqlite"):
            return None
        db_path = self.database_url.split("///", maxsplit=1)[-1]
        if db_path == ":memory:":
            return None
        return Path(db_path)


def get_settings() -> Settings:
    return Settings()
