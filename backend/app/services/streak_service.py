from dataclasses import dataclass
from datetime import date


@dataclass(frozen=True)
class StreakStats:
    current_streak: int
    longest_streak: int
    missed_questions: int
    today_status: str


def calculate_streaks(
    question_days: set[date],
    voted_days: set[date],
    today: date,
    registered_on: date,
) -> StreakStats:
    eligible = sorted(
        day for day in question_days if registered_on <= day <= today
    )
    closed = [day for day in eligible if day < today]

    missed = sum(1 for day in closed if day not in voted_days)

    sequence = list(closed)
    if today in eligible and today in voted_days:
        sequence.append(today)

    longest = 0
    run = 0

    for day in sequence:
        if day in voted_days:
            run += 1
            longest = max(longest, run)
        else:
            run = 0

    current = run

    if today not in eligible:
        today_status = "no_question"
    elif today in voted_days:
        today_status = "voted"
    else:
        today_status = "pending"

    return StreakStats(
        current_streak=current,
        longest_streak=longest,
        missed_questions=missed,
        today_status=today_status,
    )
