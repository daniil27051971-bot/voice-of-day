import logging
from datetime import date

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.orm import Session

from app.models import Achievement, User, UserAchievement
from app.services import stats_service


logger = logging.getLogger(__name__)


RULES = {
    "first_vote": lambda metrics: metrics.total_votes >= 1,
    "streak_7": lambda metrics: metrics.longest_streak >= 7,
    "streak_30": lambda metrics: metrics.longest_streak >= 30,
    "votes_100": lambda metrics: metrics.total_votes >= 100,
    "against_majority_10": lambda metrics: metrics.against_majority_count >= 10,
    "suggestions_5": lambda metrics: metrics.suggestions_count >= 5,
}


def evaluate_achievements(
    session: Session,
    user_id: int,
    today: date,
    metrics=None,
) -> list[Achievement]:
    if metrics is None:
        user = session.get(User, user_id)
        if user is None:
            return []
        metrics = stats_service.compute_metrics(session, user, today)

    achievements = session.scalars(
        select(Achievement).order_by(Achievement.id)
    ).all()

    if not achievements:
        logger.warning(
            "Achievement catalogue is empty; skipping achievement evaluation"
        )
        return []

    eligible = [
        achievement
        for achievement in achievements
        if RULES.get(achievement.code)
        and RULES[achievement.code](metrics)
    ]
    if not eligible:
        return []

    statement = (
        pg_insert(UserAchievement)
        .values(
            [
                {
                    "user_id": user_id,
                    "achievement_id": achievement.id,
                }
                for achievement in eligible
            ]
        )
        .on_conflict_do_nothing(index_elements=["user_id", "achievement_id"])
        .returning(UserAchievement.achievement_id)
    )

    inserted_ids = set(session.scalars(statement).all())
    session.flush()

    return [
        achievement
        for achievement in eligible
        if achievement.id in inserted_ids
    ]
