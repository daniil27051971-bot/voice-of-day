from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.clock import get_today
from app.core.rate_limit import limiter, user_or_ip_key
from app.models import User
from app.schemas.suggestion import SuggestionCreate, SuggestionPage, SuggestionPublic
from app.services import suggestion_service


router = APIRouter(prefix="/suggestions", tags=["suggestions"])


@router.post("", response_model=SuggestionPublic, status_code=201)
@limiter.limit("5/hour", key_func=user_or_ip_key)
def create_suggestion(
    request: Request,
    payload: SuggestionCreate,
    today=Depends(get_today),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    suggestion = suggestion_service.create_suggestion(
        db,
        user=current_user,
        payload=payload,
        today=today,
    )
    return suggestion_service.to_public(suggestion)


@router.get("/me", response_model=SuggestionPage)
def my_suggestions(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return suggestion_service.list_my_suggestions(
        db,
        user=current_user,
        page=page,
        page_size=page_size,
    )
