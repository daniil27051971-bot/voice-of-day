from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.clock import get_now
from app.core.config import settings
from app.core.rate_limit import limiter
from app.models import User
from app.schemas.auth import (
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UserPublic,
)
from app.services import auth_service


router = APIRouter(prefix="/auth", tags=["auth"])


def _set_refresh_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        key="refresh_token",
        value=token,
        max_age=settings.refresh_token_ttl_days * 24 * 60 * 60,
        httponly=True,
        samesite="strict",
        secure=settings.cookie_secure,
        path="/api/auth",
    )


@router.post("/register", response_model=UserPublic, status_code=201)
@limiter.limit("5/hour")
def register(
    request: Request,
    payload: RegisterRequest,
    db: Session = Depends(get_db),
):
    return auth_service.register_user(
        db,
        email=payload.email,
        username=payload.username,
        password=payload.password,
    )


@router.post("/login", response_model=TokenResponse)
@limiter.limit("10/minute")
def login(
    request: Request,
    payload: LoginRequest,
    response: Response,
    db: Session = Depends(get_db),
    now=Depends(get_now),
):
    user, tokens = auth_service.login_user(
        db,
        email=payload.email,
        password=payload.password,
        now=now,
    )
    _set_refresh_cookie(response, tokens.refresh_token)

    return TokenResponse(
        access_token=tokens.access_token,
        expires_in=tokens.expires_in,
        user=UserPublic.model_validate(user),
    )


@router.post("/refresh", response_model=TokenResponse)
@limiter.limit("30/minute")
def refresh(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    now=Depends(get_now),
):
    user, tokens = auth_service.rotate_refresh_token(
        db,
        request.cookies.get("refresh_token"),
        now,
    )
    _set_refresh_cookie(response, tokens.refresh_token)

    return TokenResponse(
        access_token=tokens.access_token,
        expires_in=tokens.expires_in,
        user=UserPublic.model_validate(user),
    )


@router.post("/logout", status_code=204)
def logout(
    request: Request,
    response: Response,
    db: Session = Depends(get_db),
    now=Depends(get_now),
) -> None:
    auth_service.logout_user(db, request.cookies.get("refresh_token"), now)
    response.delete_cookie(
        key="refresh_token",
        path="/api/auth",
        secure=settings.cookie_secure,
        httponly=True,
        samesite="strict",
    )


@router.get("/me", response_model=UserPublic)
def me(current_user: User = Depends(get_current_user)):
    return current_user
