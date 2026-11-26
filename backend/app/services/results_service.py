from collections import defaultdict

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import Question, Vote
from app.schemas.question import Results, ResultsOption


def compute_percentages(vote_counts: list[int]) -> list[int]:
    total = sum(vote_counts)
    if total == 0:
        return [0 for _ in vote_counts]

    exact = [count * 100 / total for count in vote_counts]
    percents = [int(value) for value in exact]
    remaining = 100 - sum(percents)

    order = sorted(
        range(len(vote_counts)),
        key=lambda index: (-(exact[index] - percents[index]), index),
    )

    for index in order[:remaining]:
        percents[index] += 1

    return percents


def leaders(option_votes: dict[int, int]) -> set[int]:
    top = max(option_votes.values(), default=0)
    if top == 0:
        return set()
    return {option_id for option_id, votes in option_votes.items() if votes == top}


def is_against_majority(user_option_id: int, option_votes: dict[int, int]) -> bool:
    return user_option_id not in leaders(option_votes)


def build_results_from_counts(
    question: Question,
    counts: dict[int, int],
    user_option_id: int | None = None,
) -> Results:
    options = sorted(question.options, key=lambda option: option.position)
    ordered_counts = [counts.get(option.id, 0) for option in options]
    percents = compute_percentages(ordered_counts)
    total_votes = sum(ordered_counts)
    leader_ids = leaders(
        {option.id: ordered_counts[index] for index, option in enumerate(options)}
    )

    return Results(
        question_id=question.id,
        total_votes=total_votes,
        options=[
            ResultsOption(
                option_id=option.id,
                text=option.text,
                position=option.position,
                votes=ordered_counts[index],
                percent=percents[index],
                is_leader=option.id in leader_ids,
            )
            for index, option in enumerate(options)
        ],
        leader_option_ids=[
            option.id for option in options if option.id in leader_ids
        ],
        user_option_id=user_option_id,
        user_choice_is_leading=(
            None if user_option_id is None else user_option_id in leader_ids
        ),
    )


def load_vote_counts(
    session: Session,
    question_ids: list[int],
) -> dict[int, dict[int, int]]:
    if not question_ids:
        return {}

    rows = session.execute(
        select(Vote.question_id, Vote.option_id, func.count())
        .where(Vote.question_id.in_(question_ids))
        .group_by(Vote.question_id, Vote.option_id)
    ).all()

    counts: dict[int, dict[int, int]] = defaultdict(dict)
    for question_id, option_id, votes in rows:
        counts[question_id][option_id] = votes
    return counts


def load_user_choices(
    session: Session,
    question_ids: list[int],
    user_id: int | None,
) -> dict[int, int]:
    if not question_ids or user_id is None:
        return {}

    rows = session.execute(
        select(Vote.question_id, Vote.option_id).where(
            Vote.user_id == user_id,
            Vote.question_id.in_(question_ids),
        )
    ).all()
    return {question_id: option_id for question_id, option_id in rows}


def build_results(
    session: Session,
    question: Question,
    user_option_id: int | None = None,
) -> Results:
    counts = load_vote_counts(session, [question.id])
    return build_results_from_counts(
        question,
        counts.get(question.id, {}),
        user_option_id,
    )


def build_results_batch(
    session: Session,
    questions: list[Question],
    user_id: int | None = None,
) -> dict[int, Results]:
    question_ids = [question.id for question in questions]
    counts = load_vote_counts(session, question_ids)
    user_choices = load_user_choices(session, question_ids, user_id)

    return {
        question.id: build_results_from_counts(
            question,
            counts.get(question.id, {}),
            user_choices.get(question.id),
        )
        for question in questions
    }
