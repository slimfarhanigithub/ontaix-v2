"""Tests of the plain Python reference of the eighth multistage study, on small invented rows."""

import pytest

from trial.pipeline_twelve_python import answer


def _d(i, entity, day, code, qty, cents, place, note=None, cond=False):
    return (i, entity, day, code, qty, cents, note, place, cond)


def _both(domain, index, visible):
    forwards = answer(domain, index, visible)
    backwards = answer(domain, index, tuple(list(reversed(t)) for t in visible))
    assert forwards == backwards
    assert type(forwards) is int
    return forwards


def test_66_0_drops_one_max_and_one_min():
    rows = [
        _d(1, 1, "2025-01-01", "P", 1, 500, "Barrow"),
        _d(2, 1, "2025-02-01", "P", 1, 500, "Barrow"),
        _d(3, 1, "2025-03-01", "P", 1, -200, "Barrow"),
        _d(4, 1, "2025-03-01", "P", 1, 300, "Barrow"),
        _d(5, 1, "2024-12-31", "P", 1, 9000, "Barrow"),
        _d(6, 1, "2025-03-01", "P", 1, 9000, "Barrow", "HOLD", True),
        _d(7, 1, "2025-03-01", "F", 1, 9000, "Barrow"),
    ]
    assert _both(66, 0, (rows,)) == 300 + 500
    assert _both(66, 0, (rows[:2],)) == 0


def test_66_1_sums_positive_differences():
    rows = [
        _d(1, 1, "2025-01-01", "P", 10, 0, "Hopfield"),
        _d(2, 1, "2025-01-01", "F", 4, 0, "Hopfield"),
        _d(3, 2, "2025-01-01", "F", 5, 0, "Maltby"),
        _d(4, 3, "2025-01-01", "P", -2, 0, "Barrow"),
        _d(5, 3, "2025-01-01", "F", -5, 0, "Barrow"),
    ]
    assert _both(66, 1, (rows,)) == 6 + 3


def test_66_2_removes_kilnsey_days():
    rows = [
        _d(1, 1, "2025-01-01", "P", 1, 0, "Hopfield"),
        _d(2, 1, "2025-01-01", "S", 1, 0, "Maltby"),
        _d(3, 1, "2025-01-02", "P", 1, 0, "Barrow"),
        _d(4, 1, "2025-01-02", "P", 1, 0, "Kilnsey"),
        _d(5, 1, "2025-12-31", "C", 1, 0, "Barrow"),
        _d(6, 1, "2026-01-01", "C", 1, 0, "Barrow"),
    ]
    assert _both(66, 2, (rows,)) == 2


def test_66_3_counts_rows_before_half_day():
    rows = [
        _d(1, 1, "2025-01-01", "F", 4, 0, "Hopfield"),
        _d(2, 1, "2025-01-03", "F", 2, 0, "Hopfield"),
        _d(3, 1, "2025-01-03", "F", -1, 0, "Hopfield"),
        _d(4, 1, "2025-01-05", "F", 5, 0, "Hopfield"),
        _d(5, 2, "2025-01-02", "F", 1, 0, "Maltby"),
        _d(6, 2, "2025-01-03", "F", 1, 0, "Kilnsey"),
        _d(7, 2, "2025-01-01", "F", 1, 0, "Barrow"),
    ]
    # total 10, running 4 then 5 on 2025-01-03: day D = 2025-01-03.
    assert _both(66, 3, (rows,)) == 2
    assert _both(66, 3, ([_d(1, 1, "2025-01-01", "F", -1, 0, "Hopfield")],)) == 0


def test_67_0_distinct_signed_charges():
    rows = [
        _d(1, 1, "2025-01-01", "F", 2, 500, "Crag"),
        _d(2, 1, "2025-01-01", "A", 6, -500, "Crag"),
        _d(3, 1, "2025-01-01", "A", 3, 500, "Crag"),
        _d(4, 1, "2025-01-01", "F", 4, 0, "Crag"),
        _d(5, 1, "2025-01-01", "F", 7, 99, "Crag"),
        _d(6, 1, "2025-01-01", "B", 3, 98, "Crag"),
        _d(7, 1, "2025-01-01", "F", 3, 97, "Ledge"),
    ]
    assert _both(67, 0, ([], rows)) == 3


def test_67_1_sums_ward_gaps():
    parents = [(1, "2025-01-01", 1000, "Elmfield"), (2, "2025-01-01", -50, "Fernside")]
    rows = [
        _d(1, 1, "2025-01-01", "B", 1, 300, "Crag"),
        _d(2, 1, "2025-01-02", "B", 1, 400, "Ledge"),
        _d(3, 1, "2025-01-03", "A", 1, 9999, "Crag"),
    ]
    assert _both(67, 1, (parents, rows)) == 300 + 50


def test_67_2_whole_months_clamped_from_join_day():
    parents = [(1, "2024-01-31", 0, "Elmfield"), (2, "2025-03-15", 0, "Glenrock")]
    rows = [
        _d(1, 1, "2024-02-29", "B", 1, 0, "Crag"),  # 1
        _d(2, 1, "2024-03-30", "L", 1, 0, "Crag"),  # 1, since 2024-03-31 is later
        _d(3, 1, "2024-03-31", "L", 1, 0, "Crag"),  # 2
        _d(4, 2, "2025-03-15", "B", 1, 0, "Crag"),  # 0
        _d(5, 2, "2026-03-14", "B", 1, 0, "Crag"),  # 11
        _d(6, 2, "2025-03-01", "B", 1, 0, "Crag"),  # before join
        _d(7, 2, "2026-03-15", "T", 1, 0, "Crag"),  # wrong status
    ]
    assert _both(67, 2, (parents, rows)) == 1 + 1 + 2 + 0 + 11


def test_67_3_counts_sessions_after_break_even():
    parents = [
        (1, "2025-01-01", 1000, "Elmfield"),
        (2, "2025-01-01", 0, "Elmfield"),
        (3, "2025-01-01", 500, "Holloway"),
    ]
    rows = [
        _d(10, 1, "2025-01-02", "B", 1, 600, "Crag"),
        _d(11, 1, "2025-01-02", "A", 1, -200, "Crag"),
        _d(9, 1, "2025-01-03", "B", 1, 600, "Crag"),
        _d(12, 1, "2025-01-04", "B", 1, 1, "Crag"),
        _d(13, 1, "2025-01-05", "B", 1, 1, "Crag"),
        _d(20, 2, "2025-01-02", "B", 1, 600, "Crag"),
        _d(30, 3, "2025-01-02", "B", 1, 100, "Crag"),
    ]
    assert _both(67, 3, (parents, rows)) == 2


@pytest.mark.parametrize(
    ("costs", "expected"),
    [([10, 15], 13), ([-10, -15], -13), ([10, 14], 12), ([-10, -14], -12), ([1, 1, 2], 1)],
)
def test_68_0_rounds_half_away_from_zero(costs, expected):
    rows = [_d(i, 1, "2025-01-01", "S", 2 + i % 7, c, "Saltgate") for i, c in enumerate(costs)]
    rows.append(_d(100, 1, "2025-01-01", "S", 9, 10**6, "Saltgate"))
    rows.append(_d(101, 1, "2025-01-01", "S", 1, 10**6, "Saltgate"))
    assert _both(68, 0, (rows,)) == expected
    assert _both(68, 0, ([],)) == 0


def test_68_1_largest_absolute_difference():
    rows = [
        _d(1, 1, "2025-01-01", "S", 3, 0, "Wolds"),
        _d(2, 1, "2025-01-01", "W", 10, 0, "Wolds"),
        _d(3, 1, "2025-01-01", "S", 5, 0, "Lowfell"),
    ]
    assert _both(68, 1, (rows,)) == 7
    assert _both(68, 1, ([],)) == 0


def test_68_2_counts_gap_days():
    rows = [
        _d(1, 1, "2024-02-27", "S", 1, 0, "Highmoor"),
        _d(2, 1, "2024-03-02", "S", 1, 0, "Highmoor"),
        _d(3, 1, "2024-03-02", "S", 1, 0, "Highmoor"),
        _d(4, 1, "2024-02-29", "P", 1, 0, "Highmoor"),
        _d(5, 1, "2024-02-28", "S", 1, 0, "Lowfell"),
    ]
    assert _both(68, 2, (rows,)) == 3


def test_68_3_sums_increases():
    rows = [
        _d(2, 1, "2025-01-01", "S", 5, 0, "Wolds"),
        _d(1, 1, "2025-01-01", "S", 2, 0, "Wolds"),
        _d(3, 1, "2025-01-02", "P", 100, 0, "Wolds"),
        _d(4, 1, "2025-01-03", "S", -1, 0, "Wolds"),
        _d(5, 1, "2025-01-04", "S", 4, 0, "Wolds"),
        _d(6, 2, "2025-01-01", "S", 9, 0, "Wolds"),
    ]
    assert _both(68, 3, (rows,)) == 3 + 5


def test_unknown_question_raises():
    with pytest.raises(ValueError):
        answer(66, 4, ([],))
    with pytest.raises(ValueError):
        answer(69, 0, ([],))
