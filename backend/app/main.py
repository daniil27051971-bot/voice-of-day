from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.api.routes.admin import router as admin_router
from app.api.routes.auth import router as auth_router
from app.api.routes.categories import router as categories_router
from app.api.routes.feedback import router as feedback_router
from app.api.routes.health import router as health_router
from app.api.routes.questions import router as questions_router
from app.api.routes.suggestions import router as suggestions_router
from app.api.routes.users import router as users_router
from app.core.config import settings
from app.core.errors import register_exception_handlers
from app.core.middleware import AuthHeadersMiddleware
from app.core.rate_limit import limiter, rate_limit_handler


app = FastAPI(
    title="Voice of Day API",
    docs_url="/api/docs" if settings.app_env != "production" else None,
    openapi_url="/api/openapi.json" if settings.app_env != "production" else None,
    redoc_url=None,
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, rate_limit_handler)
register_exception_handlers(app)

app.add_middleware(SlowAPIMiddleware)
app.add_middleware(AuthHeadersMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=sorted(settings.allowed_origin_set),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health_router, prefix="/api")
app.include_router(auth_router, prefix="/api")
app.include_router(admin_router, prefix="/api")
app.include_router(categories_router, prefix="/api")
app.include_router(questions_router, prefix="/api")
app.include_router(feedback_router, prefix="/api")
app.include_router(suggestions_router, prefix="/api")
app.include_router(users_router, prefix="/api")
