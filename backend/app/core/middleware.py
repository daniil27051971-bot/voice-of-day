from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from app.core.config import settings


ORIGIN_CHECKED_PATHS = {
    "/api/auth/login",
    "/api/auth/refresh",
    "/api/auth/logout",
}


def _error_response(status_code: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={
            "error": {
                "code": code,
                "message": message,
                "details": None,
            }
        },
        headers={"Cache-Control": "no-store"},
    )


class AuthHeadersMiddleware(BaseHTTPMiddleware):
    """Origin checks and no-store headers for the whole /api/auth/* area."""

    async def dispatch(self, request: Request, call_next):
        path = request.url.path.rstrip("/") or "/"

        if request.method == "POST" and path in ORIGIN_CHECKED_PATHS:
            origin = request.headers.get("origin")
            if not origin or origin not in settings.allowed_origin_set:
                return _error_response(403, "forbidden_origin", "Недопустимый Origin")

        response = await call_next(request)

        if path.startswith("/api/auth"):
            response.headers["Cache-Control"] = "no-store"

        return response
