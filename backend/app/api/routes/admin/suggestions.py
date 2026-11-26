from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_admin
from app.core.clock import get_now
from app.schemas.admin import (
    AdminSuggestionItem,
    AdminSuggestionPage,
    ApproveRequest,
    RejectRequest,
)
from app.services import moderation_service


router = APIRouter(prefix="/suggestions")


@router.get("", response_model=AdminSuggestionPage)
def list_suggestions(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    status: str | None = None,
    db: Session = Depends(get_db),
):
    return moderation_service.list_suggestions(
        db,
        page=page,
        page_size=page_size,
        status=status,
    )


@router.post("/{suggestion_id}/approve", response_model=AdminSuggestionItem)
def approve_suggestion(
    suggestion_id: int,
    payload: ApproveRequest | None = None,
    admin=Depends(require_admin),
    now=Depends(get_now),
    db: Session = Depends(get_db),
):
    suggestion = moderation_service.approve_suggestion(
        db,
        suggestion_id=suggestion_id,
        admin=admin,
        payload=payload or ApproveRequest(),
        now=now,
    )
    return moderation_service.to_item(suggestion)


@router.post("/{suggestion_id}/reject", response_model=AdminSuggestionItem)
def reject_suggestion(
    suggestion_id: int,
    payload: RejectRequest,
    admin=Depends(require_admin),
    now=Depends(get_now),
    db: Session = Depends(get_db),
):
    suggestion = moderation_service.reject_suggestion(
        db,
        suggestion_id=suggestion_id,
        admin=admin,
        payload=payload,
        now=now,
    )
    return moderation_service.to_item(suggestion)
