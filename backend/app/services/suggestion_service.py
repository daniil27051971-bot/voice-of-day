from datetime import date
from math import ceil

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.errors import AppError
from app.models import Category, Suggestion, SuggestionOption, User
from app.schemas.question import CategoryPublic
from app.schemas.suggestion import (
    SuggestionCreate,
    SuggestionOptionPublic,
    SuggestionPage,
    SuggestionPublic,
)
from app.services import achievement_service


def to_public(suggestion: Suggestion) -> SuggestionPublic:
    question_slug = None
    if suggestion.status == "published" and suggestion.question is not None:
        question_slug = suggestion.question.slug

    return SuggestionPublic(
        id=suggestion.id,
        title=suggestion.title,
        category=CategoryPublic(
            id=suggestion.category.id,
            name=suggestion.category.name,
            slug=suggestion.category.slug,
        ),
        options=[
            SuggestionOptionPublic(position=option.position, text=option.text)
            for option in sorted(
                suggestion.options,
                key=lambda option: option.position,
            )
        ],
        status=suggestion.status,
        moderation_note=suggestion.moderation_note,
        question_slug=question_slug,
        created_at=suggestion.created_at,
    )


def create_suggestion(
    session: Session,
    *,
    user: User,
    payload: SuggestionCreate,
    today: date,
) -> Suggestion:
    category = session.get(Category, payload.category_id)
    if category is None:
        raise AppError(
            "category_not_found",
            "Категория не найдена",
            422,
        )

    suggestion = Suggestion(
        user_id=user.id,
        category_id=category.id,
        title=payload.title,
        status="pending",
    )
    suggestion.options = [
        SuggestionOption(text=text, position=position)
        for position, text in enumerate(payload.options, start=1)
    ]
    session.add(suggestion)
    session.flush()

    achievement_service.evaluate_achievements(session, user.id, today)

    return suggestion


def list_my_suggestions(
    session: Session,
    *,
    user: User,
    page: int,
    page_size: int,
) -> SuggestionPage:
    total = session.scalar(
        select(func.count())
        .select_from(Suggestion)
        .where(Suggestion.user_id == user.id)
    ) or 0

    suggestions = session.scalars(
        select(Suggestion)
        .options(
            joinedload(Suggestion.category),
            joinedload(Suggestion.question),
            selectinload(Suggestion.options),
        )
        .where(Suggestion.user_id == user.id)
        .order_by(Suggestion.created_at.desc(), Suggestion.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return SuggestionPage(
        items=[to_public(suggestion) for suggestion in suggestions],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=ceil(total / page_size) if total else 0,
    )
