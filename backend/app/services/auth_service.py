import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.errors import AppError
from app.core.security import (
    DUMMY_HASH,
    access_token_ttl_seconds,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    hash_refresh_token,
    refresh_expires_at,
    verify_password,
)
from app.models import RefreshToken, User


@dataclass
class TokenPair:
    access_token: str
    refresh_token: str
    expires_in: int


def issue_tokens(
    session: Session,
    user: User,
    now: datetime,
    family_id: uuid.UUID | None = None,
) -> TokenPair:
    family = family_id or uuid.uuid4()
    refresh_token = create_refresh_token(user.id, family, now)
    session.add(
        RefreshToken(
            user_id=user.id,
            family_id=family,
            token_hash=hash_refresh_token(refresh_token),
            expires_at=refresh_expires_at(now),
        )
    )
    session.flush()

    return TokenPair(
        access_token=create_access_token(user.id, now),
        refresh_token=refresh_token,
        expires_in=access_token_ttl_seconds(),
    )


def register_user(
    session: Session,
    *,
    email: str,
    username: str,
    password: str,
) -> User:
    normalized_email = email.strip().lower()
    normalized_username = username.strip()

    if session.scalar(select(User.id).where(User.email == normalized_email)):
        raise AppError("email_taken", "Этот email уже зарегистрирован", 409)

    if session.scalar(
        select(User.id).where(func.lower(User.username) == normalized_username.lower())
    ):
        raise AppError("username_taken", "Это имя пользователя уже занято", 409)

    user = User(
        email=normalized_email,
        username=normalized_username,
        password_hash=hash_password(password),
        role="user",
    )
    session.add(user)

    try:
        session.flush()
    except IntegrityError as error:
        session.rollback()
        message = str(error.orig)
        if "uq_users_email" in message or "users_email" in message:
            raise AppError("email_taken", "Этот email уже зарегистрирован", 409) from error
        if "uq_users_username_lower" in message:
            raise AppError("username_taken", "Это имя пользователя уже занято", 409) from error
        raise

    return user


def login_user(
    session: Session,
    *,
    email: str,
    password: str,
    now: datetime,
) -> tuple[User, TokenPair]:
    user = session.scalar(select(User).where(User.email == email.strip().lower()))

    if user is None:
        verify_password(password, DUMMY_HASH)
        raise AppError("invalid_credentials", "Неверный email или пароль", 401)

    if not verify_password(password, user.password_hash):
        raise AppError("invalid_credentials", "Неверный email или пароль", 401)

    return user, issue_tokens(session, user, now)


def revoke_family(session: Session, family_id: uuid.UUID, now: datetime) -> None:
    session.execute(
        update(RefreshToken)
        .where(
            RefreshToken.family_id == family_id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )


def rotate_refresh_token(
    session: Session,
    raw_token: str | None,
    now: datetime,
) -> tuple[User, TokenPair]:
    if not raw_token:
        raise AppError("invalid_refresh_token", "Требуется refresh-токен", 401)

    payload = decode_token(
        raw_token,
        "refresh",
        expired_code="invalid_refresh_token",
        invalid_code="invalid_refresh_token",
    )
    token_hash = hash_refresh_token(raw_token)

    record = session.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    )

    if record is None or record.expires_at <= now:
        raise AppError("invalid_refresh_token", "Недействительный refresh-токен", 401)

    if payload.get("sub") != str(record.user_id) or payload.get("fam") != str(
        record.family_id
    ):
        raise AppError("invalid_refresh_token", "Недействительный refresh-токен", 401)

    user = session.get(User, record.user_id)
    if user is None:
        raise AppError("invalid_refresh_token", "Недействительный refresh-токен", 401)

    if record.revoked_at is not None:
        elapsed = now - record.revoked_at

        if elapsed <= timedelta(seconds=settings.refresh_reuse_grace_seconds):
            raise AppError(
                "refresh_race",
                "Токен уже обновлён в другой вкладке",
                401,
            )

        revoke_family(session, record.family_id, now)
        session.commit()
        raise AppError(
            "refresh_token_reused",
            "Refresh-токен уже использован",
            401,
        )

    result = session.execute(
        update(RefreshToken)
        .where(
            RefreshToken.id == record.id,
            RefreshToken.revoked_at.is_(None),
        )
        .values(revoked_at=now)
    )

    if result.rowcount != 1:
        raise AppError("refresh_race", "Токен уже обновлён в другой вкладке", 401)

    tokens = issue_tokens(session, user, now, record.family_id)
    return user, tokens


def logout_user(session: Session, raw_token: str | None, now: datetime) -> None:
    if not raw_token:
        return

    try:
        payload = decode_token(
            raw_token,
            "refresh",
            expired_code="invalid_refresh_token",
            invalid_code="invalid_refresh_token",
        )
    except AppError:
        return

    record = session.scalar(
        select(RefreshToken).where(
            RefreshToken.token_hash == hash_refresh_token(raw_token)
        )
    )
    if record is None:
        return

    if payload.get("sub") != str(record.user_id):
        return

    revoke_family(session, record.family_id, now)
