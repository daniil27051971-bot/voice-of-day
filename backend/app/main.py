from fastapi import FastAPI

from app.api.routes.health import router as health_router
from app.core.errors import register_exception_handlers


app = FastAPI(
    title="Voice of Day API",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    redoc_url=None,
)

register_exception_handlers(app)

app.include_router(
    health_router,
    prefix="/api",
)