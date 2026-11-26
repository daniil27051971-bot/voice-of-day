from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.errors import AppError
from app.models import Question, Vote
from app.schemas.question import (
    CategoryPublic,
    OptionPublic,
    QuestionDetail,
)
from app.services import results_service


def _question_query():
    return select(Question).options(
        joinedload(Question.category),
        selectinload(Question.options),
    )


def get_today_question(session: Session, today: date) -> Question:
    question = session.scalar(
        _question_query().where(
            Question.status == "published",
            Question.publish_date == today,
        )
    )
    if question is None:
        raise AppError("no_question_today", "Сегодня пока нет вопроса", 404)
    return question


def get_public_question_by_slug(
    session: Session,
    slug: str,
    today: date,
) -> Question:
    question = session.scalar(
        _question_query().where(
            Question.slug == slug,
            Question.status == "published",
            Question.publish_date.is_not(None),
            Question.publish_date <= today,
        )
    )
    if question is None:
        raise AppError("question_not_found", "Вопрос не найден", 404)
    return question


def get_public_question_by_id(
    session: Session,
    question_id: int,
    today: date,
) -> Question:
    question = session.scalar(
        _question_query().where(
            Question.id == question_id,
            Question.status == "published",
            Question.publish_date.is_not(None),
            Question.publish_date <= today,
        )
    )
    if question is None:
        raise AppError("question_not_found", "Вопрос не найден", 404)
    return question


def get_user_option_id(
    session: Session,
    user_id: int | None,
    question_id: int,
) -> int | None:
    if user_id is None:
        return None

    return session.scalar(
        select(Vote.option_id).where(
            Vote.user_id == user_id,
            Vote.question_id == question_id,
        )
    )


def build_question_detail(
    session: Session,
    question: Question,
    today: date,
    user_id: int | None = None,
) -> QuestionDetail:
    user_option_id = get_user_option_id(session, user_id, question.id)
    has_voted = user_option_id is not None
    is_open = question.publish_date == today

    results_visible = (not is_open) or has_voted
    results = None
    if results_visible:
        results = results_service.build_results(
            session,
            question,
            user_option_id,
        )

    return QuestionDetail(
        id=question.id,
        slug=question.slug,
        title=question.title,
        category=CategoryPublic(
            id=question.category.id,
            name=question.category.name,
            slug=question.category.slug,
        ),
        publish_date=question.publish_date,
        voting_state="open" if is_open else "closed",
        options=[
            OptionPublic(id=option.id, text=option.text, position=option.position)
            for option in sorted(question.options, key=lambda option: option.position)
        ],
        has_voted=has_voted,
        user_option_id=user_option_id,
        results_visible=results_visible,
        results=results,
    )
