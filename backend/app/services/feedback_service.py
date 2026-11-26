from datetime import date

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import Feedback, Question, User, Vote
from app.schemas.feedback import FeedbackCreate, FeedbackPublic


def create_feedback(
    session: Session,
    *,
    user: User,
    question_id: int,
    payload: FeedbackCreate,
    today: date,
) -> Feedback:
    question = session.scalar(
        select(Question).where(
            Question.id == question_id,
            Question.status == "published",
            Question.publish_date.is_not(None),
            Question.publish_date <= today,
        )
    )
    if question is None:
        raise AppError("question_not_found", "Вопрос не найден", 404)

    vote = session.scalar(
        select(Vote).where(
            Vote.user_id == user.id,
            Vote.question_id == question.id,
        )
    )
    if vote is None:
        raise AppError(
            "vote_required",
            "Сначала проголосуйте в этом вопросе",
            403,
        )

    feedback = Feedback(
        user_id=user.id,
        question_id=question.id,
        rating=payload.rating,
        is_clear=payload.is_clear,
        comment=(payload.comment.strip() or None) if payload.comment else None,
    )
    session.add(feedback)

    try:
        session.flush()
    except IntegrityError as error:
        session.rollback()
        raise AppError(
            "feedback_exists",
            "Вы уже оценили этот вопрос",
            409,
        ) from error

    return feedback


def to_public(feedback: Feedback) -> FeedbackPublic:
    return FeedbackPublic(
        question_id=feedback.question_id,
        rating=feedback.rating,
        is_clear=feedback.is_clear,
        comment=feedback.comment,
        created_at=feedback.created_at,
    )


def get_my_feedback(
    session: Session,
    *,
    user: User,
    question_id: int,
) -> Feedback:
    feedback = session.scalar(
        select(Feedback).where(
            Feedback.user_id == user.id,
            Feedback.question_id == question_id,
        )
    )
    if feedback is None:
        raise AppError("feedback_not_found", "Оценка не найдена", 404)

    return feedback
