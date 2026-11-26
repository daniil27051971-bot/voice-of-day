from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.core.clock import get_today
from app.core.rate_limit import limiter, user_or_ip_key
from app.models import User
from app.schemas.feedback import FeedbackCreate, FeedbackPublic
from app.services import feedback_service


router = APIRouter(prefix="/questions", tags=["feedback"])


@router.post(
    "/{question_id}/feedback",
    response_model=FeedbackPublic,
    status_code=201,
)
@limiter.limit("20/hour", key_func=user_or_ip_key)
def create_feedback(
    request: Request,
    question_id: int,
    payload: FeedbackCreate,
    today=Depends(get_today),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    feedback = feedback_service.create_feedback(
        db,
        user=current_user,
        question_id=question_id,
        payload=payload,
        today=today,
    )
    return feedback_service.to_public(feedback)


@router.get(
    "/{question_id}/feedback/me",
    response_model=FeedbackPublic,
)
def my_feedback(
    question_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    feedback = feedback_service.get_my_feedback(
        db,
        user=current_user,
        question_id=question_id,
    )
    return feedback_service.to_public(feedback)
