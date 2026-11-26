from dataclasses import dataclass
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Category, Option, Question, Suggestion, User, Vote
from app.services import results_service, streak_service


@dataclass(frozen=True)
class UserMetrics:
    total_votes: int
    current_streak: int
    longest_streak: int
    missed_questions: int
    against_majority_count: int
    against_majority_share: float | None
    today_status: str
    member_since: date
    suggestions_count: int


def _visible_questions_condition():
    return (
        Question.status == "published",
        Question.publish_date.is_not(None),
    )


def compute_metrics(
    session: Session,
    user: User,
    today: date,
) -> UserMetrics:
    question_days = set(
        session.scalars(
            select(Question.publish_date).where(
                *_visible_questions_condition(),
                Question.publish_date <= today,
            )
        ).all()
    )

    vote_rows = session.execute(
        select(Vote.question_id, Question.publish_date, Vote.option_id)
        .join(Question, Vote.question_id == Question.id)
        .where(
            Vote.user_id == user.id,
            *_visible_questions_condition(),
            Question.publish_date <= today,
        )
    ).all()

    voted_days = {publish_date for _, publish_date, _ in vote_rows}
    registered_on = user.created_at.date()

    streaks = streak_service.calculate_streaks(
        question_days,
        voted_days,
        today,
        registered_on,
    )

    completed_votes = [
        row for row in vote_rows if row.publish_date < today
    ]
    completed_question_ids = [row.question_id for row in completed_votes]
    counts = results_service.load_vote_counts(session, completed_question_ids)

    against_majority_count = 0
    for question_id, _, option_id in completed_votes:
        leader_ids = results_service.leaders(counts.get(question_id, {}))
        if option_id not in leader_ids:
            against_majority_count += 1

    completed_count = len(completed_votes)
    share = (
        against_majority_count / completed_count
        if completed_count
        else None
    )
    suggestions_count = session.scalar(
        select(func.count())
        .select_from(Suggestion)
        .where(Suggestion.user_id == user.id)
    ) or 0

    return UserMetrics(
        total_votes=len(vote_rows),
        current_streak=streaks.current_streak,
        longest_streak=streaks.longest_streak,
        missed_questions=streaks.missed_questions,
        against_majority_count=against_majority_count,
        against_majority_share=share,
        today_status=streaks.today_status,
        member_since=registered_on,
        suggestions_count=suggestions_count,
    )


def get_vote_history(
    session: Session,
    user: User,
    today: date,
    page: int,
    page_size: int,
) -> tuple[list[dict], int]:
    conditions = (
        Vote.user_id == user.id,
        *_visible_questions_condition(),
        Question.publish_date <= today,
    )

    total = session.scalar(
        select(func.count())
        .select_from(Vote)
        .join(Question, Vote.question_id == Question.id)
        .where(*conditions)
    ) or 0

    rows = session.execute(
        select(Vote, Question, Category, Option)
        .join(Question, Vote.question_id == Question.id)
        .join(Category, Question.category_id == Category.id)
        .join(Option, Vote.option_id == Option.id)
        .where(*conditions)
        .order_by(Question.publish_date.desc(), Vote.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()

    completed_question_ids = [
        question.id
        for _, question, _, _ in rows
        if question.publish_date < today
    ]
    counts = results_service.load_vote_counts(session, completed_question_ids)

    items = []
    for vote, question, category, option in rows:
        if question.publish_date == today:
            result = "pending"
        else:
            leader_ids = results_service.leaders(
                counts.get(question.id, {})
            )
            result = (
                "with_majority"
                if option.id in leader_ids
                else "against_majority"
            )

        items.append(
            {
                "question_id": question.id,
                "slug": question.slug,
                "title": question.title,
                "category": {
                    "id": category.id,
                    "name": category.name,
                    "slug": category.slug,
                },
                "publish_date": question.publish_date,
                "option_id": option.id,
                "option_text": option.text,
                "result": result,
            }
        )

    return items, total
