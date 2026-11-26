from datetime import date, timedelta
from math import ceil

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.errors import AppError
from app.models import Category, Question
from app.schemas.archive import ArchiveItem, ArchivePage
from app.schemas.question import CategoryPublic
from app.services import results_service


DEFAULT_WINDOW_DAYS = 60


def list_archive(
    session: Session,
    *,
    today: date,
    page: int,
    page_size: int,
    category: str | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
    user_id: int | None = None,
) -> ArchivePage:
    start = date_from or today - timedelta(days=DEFAULT_WINDOW_DAYS)
    end = date_to or today - timedelta(days=1)

    if end > today - timedelta(days=1):
        end = today - timedelta(days=1)

    if start > end:
        raise AppError(
            "invalid_date_range",
            "Дата начала не может быть позже даты конца",
            422,
            details=[
                {
                    "field": "date_from",
                    "message": "Дата начала должна быть не позже даты конца",
                }
            ],
        )

    conditions = [
        Question.status == "published",
        Question.publish_date.is_not(None),
        Question.publish_date < today,
        Question.publish_date >= start,
        Question.publish_date <= end,
    ]

    count_query = select(func.count()).select_from(Question).where(*conditions)
    items_query = (
        select(Question)
        .options(
            joinedload(Question.category),
            selectinload(Question.options),
        )
        .where(*conditions)
        .order_by(Question.publish_date.desc(), Question.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )

    if category:
        count_query = count_query.join(Question.category).where(
            Category.slug == category
        )
        items_query = items_query.join(Question.category).where(
            Category.slug == category
        )

    total = session.scalar(count_query) or 0
    questions = session.scalars(items_query).all()
    results = results_service.build_results_batch(session, questions, user_id)

    items = []
    for question in questions:
        result = results[question.id]
        items.append(
            ArchiveItem(
                id=question.id,
                slug=question.slug,
                title=question.title,
                category=CategoryPublic(
                    id=question.category.id,
                    name=question.category.name,
                    slug=question.category.slug,
                ),
                publish_date=question.publish_date,
                total_votes=result.total_votes,
                options=result.options,
                user_option_id=result.user_option_id,
            )
        )

    return ArchivePage(
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=ceil(total / page_size) if total else 0,
    )
