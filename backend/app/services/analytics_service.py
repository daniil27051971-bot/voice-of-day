from datetime import date, timedelta

from sqlalchemy import Date, cast, func, select
from sqlalchemy.orm import Session

from app.models import (
    Category,
    Feedback,
    Question,
    Suggestion,
    User,
    Vote,
)
from app.schemas.admin import (
    ActivityDay,
    AnalyticsResponse,
    AnalyticsTotals,
    PopularCategory,
)


def _status_counts(session: Session, model, column, keys: list[str]) -> dict[str, int]:
    counts = {key: 0 for key in keys}
    rows = session.execute(
        select(column, func.count()).select_from(model).group_by(column)
    ).all()
    for value, count in rows:
        counts[value] = count
    return counts


def build_analytics(session: Session, today: date) -> AnalyticsResponse:
    users = session.scalar(select(func.count()).select_from(User)) or 0
    votes = session.scalar(select(func.count()).select_from(Vote)) or 0
    feedback_count = session.scalar(
        select(func.count()).select_from(Feedback)
    ) or 0
    average_rating = session.scalar(select(func.avg(Feedback.rating)))

    questions_by_status = _status_counts(
        session,
        Question,
        Question.status,
        ["draft", "published", "archived"],
    )
    suggestions_by_status = _status_counts(
        session,
        Suggestion,
        Suggestion.status,
        ["pending", "approved", "rejected", "published"],
    )

    start = today - timedelta(days=29)
    activity_rows = session.execute(
        select(
            cast(Vote.created_at, Date),
            func.count(func.distinct(Vote.user_id)),
            func.count(),
        )
        .where(cast(Vote.created_at, Date) >= start)
        .group_by(cast(Vote.created_at, Date))
    ).all()
    activity_by_date = {
        row_date: (voters, votes_count)
        for row_date, voters, votes_count in activity_rows
    }

    activity = []
    for offset in range(30):
        day = start + timedelta(days=offset)
        voters, day_votes = activity_by_date.get(day, (0, 0))
        activity.append(ActivityDay(date=day, voters=voters, votes=day_votes))

    popular_rows = session.execute(
        select(
            Category.id,
            Category.name,
            func.count(Vote.id),
        )
        .join(Question, Question.category_id == Category.id)
        .join(Vote, Vote.question_id == Question.id)
        .group_by(Category.id, Category.name)
        .order_by(func.count(Vote.id).desc(), Category.id.asc())
        .limit(5)
    ).all()

    return AnalyticsResponse(
        totals=AnalyticsTotals(
            users=users,
            votes=votes,
            questions_by_status=questions_by_status,
            suggestions_by_status=suggestions_by_status,
            feedback_count=feedback_count,
            average_rating=(
                round(float(average_rating), 2)
                if average_rating is not None
                else None
            ),
        ),
        activity_last_30_days=activity,
        popular_categories=[
            PopularCategory(
                category_id=category_id,
                name=name,
                votes=votes_count,
            )
            for category_id, name, votes_count in popular_rows
        ],
    )
