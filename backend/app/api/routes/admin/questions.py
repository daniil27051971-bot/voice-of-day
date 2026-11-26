from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_db, require_admin
from app.core.clock import get_now, get_today
from app.schemas.admin import (
    AdminFeedbackPage,
    AdminQuestion,
    AdminQuestionCreate,
    AdminQuestionPage,
    AdminQuestionUpdate,
    PublishRequest,
)
from app.services import admin_question_service


router = APIRouter(prefix="/questions")


@router.get("", response_model=AdminQuestionPage)
def list_questions(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    status: str | None = None,
    category_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    db: Session = Depends(get_db),
):
    return admin_question_service.list_questions(
        db,
        page=page,
        page_size=page_size,
        status=status,
        category_id=category_id,
        date_from=date_from,
        date_to=date_to,
    )


@router.post("", response_model=AdminQuestion, status_code=201)
def create_question(
    payload: AdminQuestionCreate,
    admin=Depends(require_admin),
    now=Depends(get_now),
    db: Session = Depends(get_db),
):
    question = admin_question_service.create_question(
        db,
        payload=payload,
        admin=admin,
        now=now,
    )
    return admin_question_service.question_to_detail(db, question)


@router.get("/{question_id}", response_model=AdminQuestion)
def get_question(question_id: int, db: Session = Depends(get_db)):
    question = admin_question_service.get_question(db, question_id)
    return admin_question_service.question_to_detail(db, question)


@router.put("/{question_id}", response_model=AdminQuestion)
def update_question(
    question_id: int,
    payload: AdminQuestionUpdate,
    now=Depends(get_now),
    db: Session = Depends(get_db),
):
    question = admin_question_service.update_question(
        db,
        question_id=question_id,
        payload=payload,
        now=now,
    )
    return admin_question_service.question_to_detail(db, question)


@router.delete("/{question_id}", status_code=204)
def delete_question(question_id: int, db: Session = Depends(get_db)) -> None:
    admin_question_service.delete_question(db, question_id)


@router.post("/{question_id}/publish", response_model=AdminQuestion)
def publish_question(
    question_id: int,
    payload: PublishRequest | None = None,
    now=Depends(get_now),
    today=Depends(get_today),
    db: Session = Depends(get_db),
):
    question = admin_question_service.publish_question(
        db,
        question_id=question_id,
        payload=payload or PublishRequest(),
        now=now,
        today=today,
    )
    return admin_question_service.question_to_detail(db, question)


@router.post("/{question_id}/archive", response_model=AdminQuestion)
def archive_question(
    question_id: int,
    now=Depends(get_now),
    db: Session = Depends(get_db),
):
    question = admin_question_service.archive_question(
        db,
        question_id=question_id,
        now=now,
    )
    return admin_question_service.question_to_detail(db, question)


@router.get("/{question_id}/feedback", response_model=AdminFeedbackPage)
def question_feedback(
    question_id: int,
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
):
    return admin_question_service.feedback_page(
        db,
        question_id=question_id,
        page=page,
        page_size=page_size,
    )
