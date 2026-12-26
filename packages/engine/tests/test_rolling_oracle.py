"""Hand-calculated calendar examples using only synthetic rows."""

import pytest

from trial.rolling_oracle import expected


def plan(**overrides):
    return {
        "group": "entity",
        "days": 1,
        "best": "max",
        "tie": "latest",
        "score": "quantity",
        "score_codes": ["A"],
        "value": "cents",
        "value_codes": ["B"],
        **overrides,
    }


def rows(*events):
    return [
        (i, entity, day, code, quantity, cents, None, area, bool(i % 2))
        for i, (entity, day, code, quantity, cents, area) in enumerate(events, 1)
    ]


def test_leap_day_inclusive_boundary_and_calendar_gaps():
    data = rows(
        (1, "2024-03-08", "A", 12, 100, "w"),
        (1, "2024-02-28", "A", 5, 800, "w"),
        (1, "2024-03-01", "A", 9, 7, "w"),
        (1, "2024-02-29", "A", 6, 40, "w"),
    )
    # Scores in calendar order are 5, 11, 15, 12.
    assert expected(plan(days=2, value_codes=[]), data) == 47


def test_366_days_cover_exactly_the_leap_year():
    data = rows(
        (1, "2023-12-31", "A", 1, 20, "w"),
        (1, "2024-01-01", "A", 2, 5, "w"),
        (1, "2024-12-31", "A", 4, 30, "w"),
    )
    assert expected(plan(days=366, value_codes=[]), data) == 35


def test_area_and_entity_choose_independent_winners():
    data = rows(
        (1, "2025-01-01", "A", 2, 10, "x"),
        (1, "2025-01-02", "B", 5, -2, "y"),
        (2, "2025-01-01", "C", 6, 9, "y"),
        (2, "2025-01-02", "A", 1, 100, "x"),
    )
    p = plan(score_codes=[], value_codes=[])
    assert expected(p, data) == 7
    assert expected(dict(p, group="area"), data) == 19


def test_same_day_events_and_independent_overlapping_filters():
    data = rows(
        (1, "2025-05-01", "A", 5, 99, "n"),
        (1, "2025-05-01", "C", 0, -7, "n"),
        (1, "2025-05-01", "B", 3, 10, "n"),
        (1, "2025-05-01", "B", 2, -9, "n"),
        (1, "2025-05-02", "C", 99, 55, "n"),
    )
    p = plan(score="count", score_codes=["C", "A", "A"], value_codes=["B", "C"])
    assert expected(p, data) == -6


@pytest.mark.parametrize("eligible", ["observed", "events", "positive"])
def test_scoring_event_can_precede_winning_end_day(eligible):
    data = rows(
        (1, "2025-04-04", "B", 1, 0, "x"),
        (1, "2025-04-02", "B", 0, 0, "x"),
        (1, "2025-04-01", "A", 5, 0, "x"),
        (1, "2025-04-03", "B", 0, 0, "x"),
    )
    p = plan(days=3, value="count")
    assert expected(p, data, eligible=eligible) == 2
    assert expected(dict(p, tie="earliest"), data, eligible=eligible) == 0


def test_no_score_zero_score_and_positive_score_are_distinct():
    data = rows(
        (1, "2025-03-01", "B", 10, 0, "x"),
        (1, "2025-03-02", "A", 0, -5, "x"),
        (1, "2025-03-02", "A", 0, 5, "x"),
        (1, "2025-03-02", "B", 20, 0, "x"),
        (1, "2025-03-03", "A", 0, 8, "x"),
        (1, "2025-03-03", "B", 30, 0, "x"),
    )
    p = plan(score="cents", value="quantity", best="min", tie="earliest")
    assert expected(p, data) == 10
    assert expected(p, data, eligible="events") == 20
    assert expected(p, data, eligible="positive") == 30


def test_negative_scores_and_groups_without_eligible_windows():
    data = rows(
        (1, "2025-01-01", "A", 1, -3, "x"),
        (1, "2025-01-02", "A", 2, -7, "x"),
        (1, "2025-01-03", "B", 3, 90, "x"),
        (2, "2025-01-01", "B", 4, 99, "x"),
    )
    p = plan(score="cents", value="quantity", value_codes=[])
    assert expected(p, data) == 7
    assert expected(p, data, eligible="events") == 1
    assert expected(dict(p, best="min"), data, eligible="events") == 2
    assert expected(p, data, eligible="positive") == 0


def test_empty_and_full_input():
    p = plan(score="count", score_codes=[], value_codes=[])
    assert expected(p, []) == 0
    data = rows(*([(1, "2024-05-01", "B", 0, -999999, "x")] * 400))
    result = expected(p, data)
    assert type(result) is int
    assert result == -399999600


@pytest.mark.parametrize(
    "field,bad",
    [
        ("group", "status"),
        ("score", "mean"),
        ("value", "total"),
        ("tie", "random"),
        ("best", "all"),
        ("days", 0),
        ("days", 367),
        ("days", True),
        ("days", 1.5),
        ("score_codes", "A"),
        ("value_codes", ["AA"]),
    ],
)
def test_reject_invalid_plan_even_without_rows(field, bad):
    with pytest.raises(ValueError, match=field):
        expected(plan(**{field: bad}), [])


def test_reject_unknown_eligibility():
    with pytest.raises(ValueError, match="eligible"):
        expected(plan(), [], eligible="sometimes")
