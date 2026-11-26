from datetime import date

from fastapi import APIRouter, Depends, Query, Request
from sqlalchemy.orm import Session

from app.api.deps import (
    get_current_user,
    get_current_user_optional,
    get_db,
)
from app.core.clock import get_today
from app.core.rate_limit import limiter, user_or_ip_key
from app.models import User
from app.schemas.archive import ArchivePage
from app.schemas.question import QuestionDetail, Results, VoteRequest, VoteResponse
from app.services import archive_service, question_service, vote_service


router = APIRouter(prefix="/questions", tags=["questions"])


@router.get("", response_model=ArchivePage)
def archive(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    category: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    today: date = Depends(get_today),
    current_user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    return archive_service.list_archive(
        db,
        today=today,
        page=page,
        page_size=page_size,
        category=category,
        date_from=date_from,
        date_to=date_to,
        user_id=current_user.id if current_user else None,
    )


@router.get("/today", response_model=QuestionDetail)
def today_question(
    today: date = Depends(get_today),
    current_user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    question = question_service.get_today_question(db, today)
    return question_service.build_question_detail(
        db,
        question,
        today,
        current_user.id if current_user else None,
    )


@router.get("/{question_id}/results", response_model=Results)
def question_results(
    question_id: int,
    today: date = Depends(get_today),
    current_user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    question = question_service.get_public_question_by_id(db, question_id, today)
    return vote_service.get_visible_results(
        db,
        question=question,
        today=today,
        user_id=current_user.id if current_user else None,
    )


@router.post("/{question_id}/vote", response_model=VoteResponse, status_code=201)
@limiter.limit("30/minute", key_func=user_or_ip_key)
def vote(
    request: Request,
    question_id: int,
    payload: VoteRequest,
    today: date = Depends(get_today),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    question_service.get_public_question_by_id(db, question_id, today)
    return vote_service.cast_vote(
        db,
        user=current_user,
        question_id=question_id,
        option_id=payload.option_id,
        today=today,
    )


@router.get("/{slug}", response_model=QuestionDetail)
def question_by_slug(
    slug: str,
    today: date = Depends(get_today),
    current_user: User | None = Depends(get_current_user_optional),
    db: Session = Depends(get_db),
):
    question = question_service.get_public_question_by_slug(db, slug, today)
    return question_service.build_question_detail(
        db,
        question,
        today,
        current_user.id if current_user else None,
    )
