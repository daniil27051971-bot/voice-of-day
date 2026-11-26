from fastapi import APIRouter, Depends

from app.api.deps import require_admin
from app.api.routes.admin import analytics, categories, questions, suggestions, users


router = APIRouter(
    prefix="/admin",
    dependencies=[Depends(require_admin)],
)
router.include_router(questions.router)
router.include_router(categories.router)
router.include_router(suggestions.router)
router.include_router(users.router)
router.include_router(analytics.router)
