from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.errors import AppError
from app.models import Question, User, Vote
from app.schemas.achievement import AchievementShort
from app.schemas.question import Results, VoteResponse
from app.services import achievement_service, results_service


def cast_vote(
    session: Session,
    *,
    user: User,
    question_id: int,
    option_id: int,
    today,
) -> VoteResponse:
    question = session.scalar(
        select(Question)
        .options(selectinload(Question.options))
        .where(Question.id == question_id)
    )

    if (
        question is None
        or question.status != "published"
        or question.publish_date is None
        or question.publish_date > today
    ):
        raise AppError("question_not_found", "Вопрос не найден", 404)

    if question.publish_date < today:
        raise AppError("voting_closed", "Голосование завершено", 409)

    option = next(
        (item for item in question.options if item.id == option_id),
        None,
    )
    if option is None:
        raise AppError("invalid_option", "Недоступный вариант ответа", 422)

    created_at = datetime.now(timezone.utc)
    vote = Vote(
        user_id=user.id,
        question_id=question.id,
        option_id=option.id,
        created_at=created_at,
    )
    session.add(vote)

    try:
        session.flush()
    except IntegrityError as error:
        session.rollback()
        raise AppError(
            "already_voted",
            "Вы уже голосовали в этом вопросе",
            409,
        ) from error

    results = results_service.build_results(session, question, option.id)
    new_achievements = achievement_service.evaluate_achievements(
        session,
        user.id,
        today,
    )

    return VoteResponse(
        question_id=question.id,
        option_id=option.id,
        voted_at=created_at,
        results=results,
        new_achievements=[
            AchievementShort.model_validate(achievement)
            for achievement in new_achievements
        ],
    )


def get_visible_results(
    session: Session,
    *,
    question: Question,
    today,
    user_id: int | None,
) -> Results:
    user_option_id = session.scalar(
        select(Vote.option_id).where(
            Vote.user_id == user_id,
            Vote.question_id == question.id,
        )
    ) if user_id is not None else None

    if question.publish_date == today and user_option_id is None:
        raise AppError(
            "results_hidden",
            "Результаты появятся после голосования",
            403,
        )

    return results_service.build_results(session, question, user_option_id)
