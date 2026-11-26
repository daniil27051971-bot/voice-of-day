from datetime import date, timedelta

import pytest

from app.services.streak_service import calculate_streaks


TODAY = date(2030, 1, 10)


def day(offset: int) -> date:
    return TODAY + timedelta(days=offset)


def run(question_offsets, voted_offsets, registered_offset=-100):
    return calculate_streaks(
        {day(offset) for offset in question_offsets},
        {day(offset) for offset in voted_offsets},
        TODAY,
        day(registered_offset),
    )


@pytest.mark.parametrize(
    "question_offsets, voted_offsets, registered_offset, expected",
    [
        # A: all four days voted.
        ([-3, -2, -1, 0], [-3, -2, -1, 0], -100, (4, 4, 0, "voted")),
        # B: today not voted yet.
        ([-3, -2, -1, 0], [-3, -2, -1], -100, (3, 3, 0, "pending")),
        # C: gap at T-2, today voted.
        ([-3, -2, -1, 0], [-3, -1, 0], -100, (2, 2, 1, "voted")),
        # D: no question at T-2.
        ([-4, -3, -1, 0], [-4, -3, -1, 0], -100, (4, 4, 0, "voted")),
        # E: lost streak, T-1 and today not voted.
        ([-3, -2, -1, 0], [-3, -2], -100, (0, 2, 1, "pending")),
        # F: no question today.
        ([-3, -2, -1], [-3, -2, -1], -100, (3, 3, 0, "no_question")),
        # G: registered today, one vote.
        ([0], [0], 0, (1, 1, 0, "voted")),
        # H: registration limits eligible days.
        ([-5, -4, -3, -2, -1, 0], [-2, -1, 0], -2, (3, 3, 0, "voted")),
        # I: archived T-2 is not part of question_days.
        ([-3, -1, 0], [-3, -1, 0], -100, (3, 3, 0, "voted")),
    ],
    ids=["A", "B", "C", "D", "E", "F", "G", "H", "I"],
)
def test_calculate_streaks_table(
    question_offsets,
    voted_offsets,
    registered_offset,
    expected,
):
    result = run(question_offsets, voted_offsets, registered_offset)

    assert (
        result.current_streak,
        result.longest_streak,
        result.missed_questions,
        result.today_status,
    ) == expected


def test_first_vote_on_registration_day():
    result = run([0, 1], [0], registered_offset=0)

    assert result.current_streak == 1
    assert result.longest_streak == 1
    assert result.missed_questions == 0
