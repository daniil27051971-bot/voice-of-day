from fastapi import Request
from fastapi.responses import JSONResponse
from slowapi import Limiter
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

from app.core.config import settings
from app.core.errors import AppError
from app.core.security import decode_token


def user_or_ip_key(request: Request) -> str:
    authorization = request.headers.get("authorization", "")
    if authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1]
        try:
            payload = decode_token(token, "access")
            return f"user:{payload['sub']}"
        except AppError:
            pass
    return f"ip:{get_remote_address(request)}"


limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["120/minute"],
    enabled=settings.rate_limit_enabled,
    headers_enabled=False,
)


def rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
    response = JSONResponse(
        status_code=429,
        content={
            "error": {
                "code": "rate_limited",
                "message": "Слишком много запросов. Попробуйте позже.",
                "details": None,
            }
        },
    )

    try:
        response = request.app.state.limiter._inject_headers(
            response,
            request.state.view_rate_limit,
        )
    except Exception:
        response = JSONResponse(
            status_code=429,
            content={
                "error": {
                    "code": "rate_limited",
                    "message": "Слишком много запросов. Попробуйте позже.",
                    "details": None,
                }
            },
        )

    response.headers.setdefault("Retry-After", "60")
    return response
