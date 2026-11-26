from app.services.results_service import (
    compute_percentages,
    is_against_majority,
    leaders,
)


def test_percentages_use_largest_remainder_and_tie_by_position():
    assert compute_percentages([1, 1, 1]) == [34, 33, 33]
    assert compute_percentages([1, 1]) == [50, 50]
    assert compute_percentages([2, 1, 0]) == [67, 33, 0]
    assert compute_percentages([0, 0, 0]) == [0, 0, 0]


def test_percentages_always_sum_to_one_hundred():
    cases = [
        [1],
        [1, 2],
        [1, 2, 3],
        [7, 7, 7, 7],
        [0, 9],
        [3, 0, 0],
        [5, 3, 2, 1],
    ]

    for counts in cases:
        result = compute_percentages(counts)
        assert sum(result) == 100
        assert all(value >= 0 for value in result)


def test_leaders_return_all_tied_options_and_none_for_zero_votes():
    assert leaders({1: 5, 2: 3}) == {1}
    assert leaders({1: 4, 2: 4}) == {1, 2}
    assert leaders({1: 0, 2: 0}) == set()
    assert leaders({}) == set()


def test_against_majority():
    votes = {1: 5, 2: 3}
    assert is_against_majority(2, votes) is True
    assert is_against_majority(1, votes) is False

    tied = {1: 4, 2: 4, 3: 1}
    assert is_against_majority(2, tied) is False
    assert is_against_majority(3, tied) is True
