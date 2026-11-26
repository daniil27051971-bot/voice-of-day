import hashlib
import uuid
from datetime import datetime, timedelta

import jwt
from jwt import ExpiredSignatureError, InvalidTokenError
from pwdlib import PasswordHash

from app.core.config import settings
from app.core.errors import AppError


password_hash = PasswordHash.recommended()
DUMMY_HASH = password_hash.hash("dummy-password-for-timing")


def hash_password(password: str) -> str:
    return password_hash.hash(password)


def verify_password(password: str, password_digest: str) -> bool:
    try:
        return password_hash.verify(password, password_digest)
    except Exception:
        return False


def hash_refresh_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_access_token(user_id: int, now: datetime) -> str:
    expires_at = now + timedelta(minutes=settings.access_token_ttl_minutes)
    return jwt.encode(
        {
            "sub": str(user_id),
            "type": "access",
            "iat": now,
            "exp": expires_at,
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def create_refresh_token(
    user_id: int,
    family_id: uuid.UUID,
    now: datetime,
) -> str:
    expires_at = now + timedelta(days=settings.refresh_token_ttl_days)
    return jwt.encode(
        {
            "sub": str(user_id),
            "type": "refresh",
            "jti": str(uuid.uuid4()),
            "fam": str(family_id),
            "iat": now,
            "exp": expires_at,
        },
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )


def decode_token(
    token: str,
    expected_type: str,
    *,
    expired_code: str = "token_expired",
    invalid_code: str = "invalid_token",
) -> dict:
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["exp", "sub", "type"]},
        )
    except ExpiredSignatureError as error:
        raise AppError(expired_code, "Срок действия токена истёк", 401) from error
    except InvalidTokenError as error:
        raise AppError(invalid_code, "Недействительный токен", 401) from error

    if payload.get("type") != expected_type:
        raise AppError(invalid_code, "Недействительный токен", 401)

    if expected_type == "refresh" and (not payload.get("jti") or not payload.get("fam")):
        raise AppError(invalid_code, "Недействительный токен", 401)

    return payload


def refresh_expires_at(now: datetime) -> datetime:
    return now + timedelta(days=settings.refresh_token_ttl_days)


def access_token_ttl_seconds() -> int:
    return settings.access_token_ttl_minutes * 60
