from datetime import date, datetime
from math import ceil

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.errors import AppError
from app.core.slugs import generate_slug, validate_slug
from app.models import (
    Category,
    Feedback,
    Option,
    Question,
    Suggestion,
    User,
    Vote,
)
from app.schemas.admin import (
    AdminFeedbackItem,
    AdminFeedbackPage,
    AdminFeedbackSummary,
    AdminQuestion,
    AdminQuestionCreate,
    AdminQuestionListItem,
    AdminQuestionPage,
    AdminQuestionUpdate,
    PublishRequest,
)
from app.schemas.question import CategoryPublic, OptionPublic
from app.services import results_service


def _category_public(category: Category) -> CategoryPublic:
    return CategoryPublic(
        id=category.id,
        name=category.name,
        slug=category.slug,
    )


def _options_public(question: Question) -> list[OptionPublic]:
    return [
        OptionPublic(id=option.id, text=option.text, position=option.position)
        for option in sorted(question.options, key=lambda option: option.position)
    ]


def _votes_count(session: Session, question_id: int) -> int:
    return session.scalar(
        select(func.count())
        .select_from(Vote)
        .where(Vote.question_id == question_id)
    ) or 0


def _suggestion_id(session: Session, question_id: int) -> int | None:
    return session.scalar(
        select(Suggestion.id).where(Suggestion.question_id == question_id)
    )


def _get_question(session: Session, question_id: int) -> Question:
    question = session.scalar(
        select(Question)
        .options(
            joinedload(Question.category),
            selectinload(Question.options),
        )
        .where(Question.id == question_id)
    )
    if question is None:
        raise AppError("question_not_found", "Вопрос не найден", 404)
    return question


def get_question(session: Session, question_id: int) -> Question:
    return _get_question(session, question_id)


def _unique_slug(session: Session, requested: str | None) -> str:
    if requested:
        validate_slug(requested)
        if session.scalar(select(Question.id).where(Question.slug == requested)):
            raise AppError("slug_taken", "Такой slug уже занят", 409)
        return requested

    for _ in range(20):
        slug = generate_slug()
        if session.scalar(select(Question.id).where(Question.slug == slug)) is None:
            return slug

    raise AppError("slug_taken", "Не удалось подобрать уникальный slug", 409)


def _validate_category(session: Session, category_id: int) -> Category:
    category = session.get(Category, category_id)
    if category is None:
        raise AppError("category_not_found", "Категория не найдена", 422)
    return category


def create_question(
    session: Session,
    *,
    payload: AdminQuestionCreate,
    admin: User,
    now: datetime,
) -> Question:
    _validate_category(session, payload.category_id)
    slug = _unique_slug(session, payload.slug)

    question = Question(
        category_id=payload.category_id,
        title=payload.title,
        slug=slug,
        status="draft",
        publish_date=payload.publish_date,
        created_by=admin.id,
    )
    question.options = [
        Option(text=text, position=position)
        for position, text in enumerate(payload.options, start=1)
    ]
    session.add(question)

    try:
        session.flush()
    except IntegrityError as error:
        session.rollback()
        raise AppError("slug_taken", "Такой slug уже занят", 409) from error

    return question


def update_question(
    session: Session,
    *,
    question_id: int,
    payload: AdminQuestionUpdate,
    now: datetime,
) -> Question:
    question = _get_question(session, question_id)
    votes = _votes_count(session, question.id)

    if question.status == "archived" or votes > 0:
        raise AppError(
            "question_locked",
            "Вопрос нельзя редактировать после голосования или архивации",
            409,
        )

    _validate_category(session, payload.category_id)

    new_slug = question.slug
    if payload.slug is not None and payload.slug != question.slug:
        if question.status == "published":
            raise AppError(
                "question_locked",
                "Slug нельзя менять после публикации",
                409,
            )
        new_slug = _unique_slug(session, payload.slug)

    if (
        question.status == "published"
        and payload.publish_date is not None
        and payload.publish_date != question.publish_date
    ):
        busy = session.scalar(
            select(Question.id).where(
                Question.status == "published",
                Question.publish_date == payload.publish_date,
                Question.id != question.id,
            )
        )
        if busy:
            raise AppError("date_taken", "На эту дату уже есть вопрос", 409)

    if question.status == "published" and payload.publish_date is None:
        raise AppError(
            "invalid_publish_date",
            "Опубликованный вопрос должен иметь дату",
            422,
        )

    for option in list(question.options):
        session.delete(option)
    session.flush()

    question.title = payload.title
    question.category_id = payload.category_id
    question.slug = new_slug
    question.publish_date = payload.publish_date
    question.options = [
        Option(text=text, position=position)
        for position, text in enumerate(payload.options, start=1)
    ]

    try:
        session.flush()
    except IntegrityError as error:
        session.rollback()
        message = str(error.orig)
        if "uq_questions_slug" in message:
            raise AppError("slug_taken", "Такой slug уже занят", 409) from error
        if "uq_questions_published_date" in message:
            raise AppError("date_taken", "На эту дату уже есть вопрос", 409) from error
        raise

    return question


def delete_question(session: Session, question_id: int) -> None:
    question = _get_question(session, question_id)

    if question.status != "draft":
        raise AppError(
            "question_not_deletable",
            "Удалить можно только черновик",
            409,
        )

    suggestion = session.scalar(
        select(Suggestion).where(Suggestion.question_id == question.id)
    )
    if suggestion is not None:
        suggestion.question_id = None
        suggestion.status = "pending"
        suggestion.moderation_note = None
        suggestion.moderated_by = None
        suggestion.moderated_at = None

    session.delete(question)
    session.flush()


def publish_question(
    session: Session,
    *,
    question_id: int,
    payload: PublishRequest,
    now: datetime,
    today: date,
) -> Question:
    question = _get_question(session, question_id)

    if question.status != "draft":
        raise AppError("invalid_status", "Опубликовать можно только черновик", 409)

    publish_date = payload.publish_date or question.publish_date
    if publish_date is None or publish_date < today:
        raise AppError(
            "invalid_publish_date",
            "Дата публикации должна быть сегодня или позже",
            422,
        )

    if len(question.options) < 2:
        raise AppError(
            "invalid_options_count",
            "Для публикации нужно минимум два варианта",
            422,
        )

    busy = session.scalar(
        select(Question.id).where(
            Question.status == "published",
            Question.publish_date == publish_date,
            Question.id != question.id,
        )
    )
    if busy:
        raise AppError("date_taken", "На эту дату уже есть вопрос", 409)

    question.status = "published"
    question.publish_date = publish_date
    question.published_at = now

    suggestion = session.scalar(
        select(Suggestion).where(Suggestion.question_id == question.id)
    )
    if suggestion is not None:
        suggestion.status = "published"

    try:
        session.flush()
    except IntegrityError as error:
        session.rollback()
        raise AppError("date_taken", "На эту дату уже есть вопрос", 409) from error

    return question


def archive_question(
    session: Session,
    *,
    question_id: int,
    now: datetime,
) -> Question:
    question = _get_question(session, question_id)
    if question.status != "published":
        raise AppError("invalid_status", "Архивировать можно только опубликованный вопрос", 409)

    question.status = "archived"
    question.archived_at = now
    session.flush()
    return question


def question_to_detail(session: Session, question: Question) -> AdminQuestion:
    results = results_service.build_results(session, question, None)
    return AdminQuestion(
        id=question.id,
        slug=question.slug,
        title=question.title,
        status=question.status,
        publish_date=question.publish_date,
        category=_category_public(question.category),
        options=_options_public(question),
        votes_count=_votes_count(session, question.id),
        suggestion_id=_suggestion_id(session, question.id),
        results=results,
        created_at=question.created_at,
        updated_at=question.updated_at,
        published_at=question.published_at,
        archived_at=question.archived_at,
    )


def list_questions(
    session: Session,
    *,
    page: int,
    page_size: int,
    status: str | None = None,
    category_id: int | None = None,
    date_from: date | None = None,
    date_to: date | None = None,
) -> AdminQuestionPage:
    conditions = []
    if status:
        conditions.append(Question.status == status)
    if category_id:
        conditions.append(Question.category_id == category_id)
    if date_from:
        conditions.append(Question.publish_date >= date_from)
    if date_to:
        conditions.append(Question.publish_date <= date_to)

    total = session.scalar(
        select(func.count()).select_from(Question).where(*conditions)
    ) or 0

    questions = session.scalars(
        select(Question)
        .options(
            joinedload(Question.category),
            selectinload(Question.options),
        )
        .where(*conditions)
        .order_by(Question.created_at.desc(), Question.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    question_ids = [question.id for question in questions]
    votes_counts = {}
    suggestion_ids = {}
    if question_ids:
        votes_counts = dict(
            session.execute(
                select(Vote.question_id, func.count())
                .where(Vote.question_id.in_(question_ids))
                .group_by(Vote.question_id)
            ).all()
        )
        suggestion_ids = dict(
            session.execute(
                select(Suggestion.question_id, Suggestion.id).where(
                    Suggestion.question_id.in_(question_ids)
                )
            ).all()
        )

    return AdminQuestionPage(
        items=[
            AdminQuestionListItem(
                id=question.id,
                slug=question.slug,
                title=question.title,
                status=question.status,
                publish_date=question.publish_date,
                category=_category_public(question.category),
                options=_options_public(question),
                votes_count=votes_counts.get(question.id, 0),
                suggestion_id=suggestion_ids.get(question.id),
            )
            for question in questions
        ],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=ceil(total / page_size) if total else 0,
    )


def feedback_page(
    session: Session,
    *,
    question_id: int,
    page: int,
    page_size: int,
) -> AdminFeedbackPage:
    _get_question(session, question_id)

    total = session.scalar(
        select(func.count())
        .select_from(Feedback)
        .where(Feedback.question_id == question_id)
    ) or 0

    average_rating = session.scalar(
        select(func.avg(Feedback.rating)).where(
            Feedback.question_id == question_id
        )
    )
    positive_count = session.scalar(
        select(func.count())
        .select_from(Feedback)
        .where(
            Feedback.question_id == question_id,
            Feedback.rating >= 4,
        )
    ) or 0
    unclear_count = session.scalar(
        select(func.count())
        .select_from(Feedback)
        .where(
            Feedback.question_id == question_id,
            Feedback.is_clear.is_(False),
        )
    ) or 0

    rows = session.execute(
        select(Feedback, User)
        .join(User, Feedback.user_id == User.id)
        .where(Feedback.question_id == question_id)
        .order_by(Feedback.created_at.desc(), Feedback.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    return AdminFeedbackPage(
        summary=AdminFeedbackSummary(
            count=total,
            average_rating=round(float(average_rating), 2) if total else None,
            positive_share=round(positive_count / total, 2) if total else None,
            unclear_share=round(unclear_count / total, 2) if total else None,
        ),
        items=[
            AdminFeedbackItem(
                username=user.username,
                rating=feedback.rating,
                is_clear=feedback.is_clear,
                comment=feedback.comment,
                created_at=feedback.created_at,
            )
            for feedback, user in rows
        ],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=ceil(total / page_size) if total else 0,
    )
