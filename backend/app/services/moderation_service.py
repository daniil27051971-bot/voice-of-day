from math import ceil

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.errors import AppError
from app.core.slugs import generate_slug
from app.models import Option, Question, Suggestion, User
from app.schemas.admin import (
    AdminSuggestionItem,
    AdminSuggestionPage,
    ApproveRequest,
    RejectRequest,
)
from app.services import suggestion_service


def _unique_slug(session: Session) -> str:
    for _ in range(20):
        slug = generate_slug()
        if session.scalar(select(Question.id).where(Question.slug == slug)) is None:
            return slug
    raise AppError("slug_taken", "Не удалось подобрать уникальный slug", 409)


def to_item(suggestion: Suggestion) -> AdminSuggestionItem:
    public = suggestion_service.to_public(suggestion)
    return AdminSuggestionItem(
        **public.model_dump(),
        user={"id": suggestion.user.id, "username": suggestion.user.username},
        moderated_at=suggestion.moderated_at,
        question_id=suggestion.question_id,
    )


def list_suggestions(
    session: Session,
    *,
    page: int,
    page_size: int,
    status: str | None = None,
) -> AdminSuggestionPage:
    conditions = []
    if status:
        conditions.append(Suggestion.status == status)

    total = session.scalar(
        select(func.count()).select_from(Suggestion).where(*conditions)
    ) or 0

    suggestions = session.scalars(
        select(Suggestion)
        .options(
            joinedload(Suggestion.user),
            joinedload(Suggestion.category),
            joinedload(Suggestion.question),
            selectinload(Suggestion.options),
        )
        .where(*conditions)
        .order_by(Suggestion.created_at.desc(), Suggestion.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return AdminSuggestionPage(
        items=[to_item(suggestion) for suggestion in suggestions],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=ceil(total / page_size) if total else 0,
    )


def _get_pending(session: Session, suggestion_id: int) -> Suggestion:
    suggestion = session.scalar(
        select(Suggestion)
        .options(
            joinedload(Suggestion.user),
            joinedload(Suggestion.category),
            joinedload(Suggestion.question),
            selectinload(Suggestion.options),
        )
        .where(Suggestion.id == suggestion_id)
    )
    if suggestion is None:
        raise AppError("suggestion_not_found", "Предложение не найдено", 404)
    if suggestion.status != "pending":
        raise AppError(
            "invalid_status",
            "Решение можно принять только для предложения на модерации",
            409,
        )
    return suggestion


def approve_suggestion(
    session: Session,
    *,
    suggestion_id: int,
    admin: User,
    payload: ApproveRequest,
    now,
) -> Suggestion:
    suggestion = _get_pending(session, suggestion_id)

    question = Question(
        category_id=suggestion.category_id,
        title=suggestion.title,
        slug=_unique_slug(session),
        status="draft",
        created_by=admin.id,
    )
    question.options = [
        Option(text=option.text, position=option.position)
        for option in sorted(
            suggestion.options,
            key=lambda option: option.position,
        )
    ]
    session.add(question)
    session.flush()

    suggestion.question_id = question.id
    suggestion.status = "approved"
    suggestion.moderation_note = payload.note
    suggestion.moderated_by = admin.id
    suggestion.moderated_at = now
    session.flush()

    return suggestion


def reject_suggestion(
    session: Session,
    *,
    suggestion_id: int,
    admin: User,
    payload: RejectRequest,
    now,
) -> Suggestion:
    suggestion = _get_pending(session, suggestion_id)

    suggestion.status = "rejected"
    suggestion.moderation_note = payload.note
    suggestion.moderated_by = admin.id
    suggestion.moderated_at = now
    session.flush()

    return suggestion
