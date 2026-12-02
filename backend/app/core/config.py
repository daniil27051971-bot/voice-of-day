
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


PROJECT_ROOT = Path(__file__).resolve().parents[3]
DEFAULT_JWT_SECRET = "dev-only-secret-change-me-before-production"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/voice"
    app_env: str = "development"

    jwt_secret_key: str = DEFAULT_JWT_SECRET
    jwt_algorithm: str = "HS256"
    access_token_ttl_minutes: int = 15
    refresh_token_ttl_days: int = 7
    refresh_reuse_grace_seconds: int = 10
    cookie_secure: bool = False
    allowed_origins: str = "http://localhost:5173,http://localhost:8000"
    rate_limit_enabled: bool = True
    demo_password: str | None = None

    @property
    def allowed_origin_set(self) -> set[str]:
        return {
            origin.strip()
            for origin in self.allowed_origins.split(",")
            if origin.strip()
        }

    @model_validator(mode="after")
    def validate_production_security(self):
        if len(self.jwt_secret_key.encode("utf-8")) < 32:
            raise ValueError("JWT_SECRET_KEY must be at least 32 bytes")

        if self.app_env == "production":
            if self.jwt_secret_key == DEFAULT_JWT_SECRET:
                raise ValueError(
                    "JWT_SECRET_KEY must be unique in production"
                )
            if not self.cookie_secure:
                raise ValueError("COOKIE_SECURE must be true in production")

            if any(
                "localhost" in origin or "127.0.0.1" in origin
                for origin in self.allowed_origin_set
            ):
                raise ValueError(
                    "Production allowed origins must not contain localhost"
                )

        return self


settings = Settings()
