from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.core.slugs import validate_slug
from app.models import Category, Question, Suggestion
from app.schemas.admin import (
    AdminCategoryCreate,
    AdminCategoryItem,
    AdminCategoryUpdate,
)


def list_categories(session: Session) -> list[AdminCategoryItem]:
    rows = session.execute(
        select(Category, func.count(Question.id))
        .outerjoin(Question, Question.category_id == Category.id)
        .group_by(Category.id)
        .order_by(Category.name.asc())
    ).all()

    return [
        AdminCategoryItem(
            id=category.id,
            name=category.name,
            slug=category.slug,
            questions_count=count,
        )
        for category, count in rows
    ]


def _get_category(session: Session, category_id: int) -> Category:
    category = session.get(Category, category_id)
    if category is None:
        raise AppError("category_not_found", "Категория не найдена", 404)
    return category


def _validate_slug(slug: str) -> str:
    return validate_slug(slug)


def create_category(
    session: Session,
    payload: AdminCategoryCreate,
) -> Category:
    slug = _validate_slug(payload.slug)
    if not payload.name:
        raise AppError("validation_error", "Название не может быть пустым", 422)

    if session.scalar(select(Category.id).where(Category.name == payload.name)):
        raise AppError("category_name_taken", "Категория с таким именем уже есть", 409)
    if session.scalar(select(Category.id).where(Category.slug == slug)):
        raise AppError("category_slug_taken", "Категория с таким slug уже есть", 409)

    category = Category(name=payload.name, slug=slug)
    session.add(category)

    try:
        session.flush()
    except IntegrityError as error:
        session.rollback()
        message = str(error.orig)
        if "uq_categories_name" in message:
            raise AppError("category_name_taken", "Категория с таким именем уже есть", 409) from error
        raise AppError("category_slug_taken", "Категория с таким slug уже есть", 409) from error

    return category


def update_category(
    session: Session,
    category_id: int,
    payload: AdminCategoryUpdate,
) -> Category:
    category = _get_category(session, category_id)
    slug = _validate_slug(payload.slug)

    if not payload.name:
        raise AppError("validation_error", "Название не может быть пустым", 422)

    if session.scalar(
        select(Category.id).where(
            Category.name == payload.name,
            Category.id != category.id,
        )
    ):
        raise AppError("category_name_taken", "Категория с таким именем уже есть", 409)
    if session.scalar(
        select(Category.id).where(
            Category.slug == slug,
            Category.id != category.id,
        )
    ):
        raise AppError("category_slug_taken", "Категория с таким slug уже есть", 409)

    category.name = payload.name
    category.slug = slug

    try:
        session.flush()
    except IntegrityError as error:
        session.rollback()
        message = str(error.orig)
        if "uq_categories_name" in message:
            raise AppError("category_name_taken", "Категория с таким именем уже есть", 409) from error
        raise AppError("category_slug_taken", "Категория с таким slug уже есть", 409) from error

    return category


def delete_category(session: Session, category_id: int) -> None:
    category = _get_category(session, category_id)

    has_questions = session.scalar(
        select(Question.id).where(Question.category_id == category.id).limit(1)
    )
    has_suggestions = session.scalar(
        select(Suggestion.id)
        .where(Suggestion.category_id == category.id)
        .limit(1)
    )
    if has_questions or has_suggestions:
        raise AppError(
            "category_in_use",
            "Категорию нельзя удалить, пока она используется",
            409,
        )

    session.delete(category)
    session.flush()
