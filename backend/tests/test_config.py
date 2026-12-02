import pytest
from pydantic import ValidationError

from app.core.config import Settings


def test_jwt_secret_requires_at_least_32_bytes():
    with pytest.raises(ValidationError, match="at least 32 bytes"):
        Settings(_env_file=None, jwt_secret_key="too-short")


def test_production_rejects_insecure_cookie_and_local_origins():
    with pytest.raises(ValidationError, match="COOKIE_SECURE"):
        Settings(
            _env_file=None,
            app_env="production",
            jwt_secret_key="s" * 48,
            cookie_secure=False,
            allowed_origins="https://example.com",
        )

    with pytest.raises(ValidationError, match="localhost"):
        Settings(
            _env_file=None,
            app_env="production",
            jwt_secret_key="s" * 48,
            cookie_secure=True,
            allowed_origins="http://localhost:5173",
        )


def test_production_accepts_unique_secret_secure_cookie_and_public_origin():
    settings = Settings(
        _env_file=None,
        app_env="production",
        jwt_secret_key="s" * 48,
        cookie_secure=True,
        allowed_origins="https://voice.example.com",
    )

    assert settings.allowed_origin_set == {"https://voice.example.com"}
