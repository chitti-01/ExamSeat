"""Environment-driven application configuration."""

from functools import lru_cache
import secrets
from typing import Literal
from urllib.parse import quote_plus

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed runtime settings loaded from environment variables or .env files."""

    model_config = SettingsConfigDict(
        env_file=(".env", "../.env"),
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "ExamSeat API"
    app_version: str = "0.1.0"
    app_env: Literal["development", "staging", "production", "test"] = "development"
    debug: bool = False
    log_level: str = "INFO"
    api_v1_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"

    database_url: str | None = None
    postgres_host: str | None = None
    postgres_port: int = 5432
    postgres_db: str | None = None
    postgres_user: str | None = None
    postgres_password: str | None = None

    db_pool_size: int = 5
    db_max_overflow: int = 10
    db_echo: bool = False

    import_temp_dir: str = "tmp/imports"
    import_max_file_size_mb: int = 10
    usn_patterns_json: str | None = None

    # Authentication, RBAC & Reports configuration
    auth_secret_key: str | None = None
    auth_access_token_expire_minutes: int = 480
    auth_login_rate_limit_attempts: int = 10
    auth_login_rate_limit_window_seconds: int = 300
    institution_name: str = "University Examination Cell (Configurable — V-10 Pending)"
    reports_storage_dir: str = "tmp/reports"
    bootstrap_admin_username: str | None = None
    bootstrap_admin_email: str | None = None
    bootstrap_admin_password: str | None = None

    _dev_fallback_secret: str = secrets.token_urlsafe(48)

    @property
    def resolved_auth_secret(self) -> str:
        """Resolve signing secret for JWT authentication without hardcoding production secrets."""
        raw = self.auth_secret_key.strip() if self.auth_secret_key else ""
        if raw:
            if self.app_env == "production" and len(raw) < 32:
                raise ValueError("AUTH_SECRET_KEY must be at least 32 characters in production.")
            return raw
        if self.app_env == "production":
            raise ValueError("AUTH_SECRET_KEY environment variable is required in production.")
        return self._dev_fallback_secret

    @property
    def cors_origins_list(self) -> list[str]:
        """Return configured CORS origins as a cleaned list."""
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def resolved_database_url(self) -> str | None:
        """Resolve SQLAlchemy PostgreSQL URL using the psycopg v3 driver.

        Returns None when neither DATABASE_URL nor complete POSTGRES_* settings
        are configured, ensuring credentials are never hardcoded.
        """
        raw_url = self.database_url.strip() if self.database_url else ""
        if raw_url:
            if raw_url.startswith("postgresql://"):
                return raw_url.replace("postgresql://", "postgresql+psycopg://", 1)
            if raw_url.startswith("postgres://"):
                return raw_url.replace("postgres://", "postgresql+psycopg://", 1)
            return raw_url

        if (
            self.postgres_host
            and self.postgres_db
            and self.postgres_user
            and self.postgres_password
        ):
            user = quote_plus(self.postgres_user)
            password = quote_plus(self.postgres_password)
            return (
                f"postgresql+psycopg://{user}:{password}"
                f"@{self.postgres_host}:{self.postgres_port}/{self.postgres_db}"
            )

        return None


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings instance."""
    return Settings()
