"""Tests of the SQLite reference of the eighth multistage study, on small invented rows."""

from datetime import date

import pytest

from trial.pipeline_twelve_sqlite import answer


def _d(
    row_id: int, entity: int, day: str, code: str, quantity: int, cents: int, place: str, cond: bool = False
) -> tuple:
    return (row_id, entity, day, code, quantity, cents, None, place, cond)


def _check(domain: int, index: int, visible: tuple[list[tuple], ...], expected: int) -> None:
    result = answer(domain, index, visible)
    assert type(result) is int
    assert result == expected
    reversed_visible = tuple(list(reversed(rows)) for rows in visible)
    assert answer(domain, index, reversed_visible) == expected


def test_66_0_trimmed_total() -> None:
    rows = [
        _d(1, 1, "2025-01-01", "P", 1, 100, "Barrow"),
        _d(2, 1, "2025-02-01", "P", 1, -50, "Barrow"),
        _d(3, 2, "2025-03-01", "P", 1, 100, "Barrow"),
        _d(4, 2, "2026-03-01", "P", 1, 30, "Barrow"),
        _d(5, 2, "2025-03-01", "P", 1, 999, "Barrow", True),
        _d(6, 2, "2024-12-31", "P", 1, 999, "Barrow"),
        _d(7, 2, "2025-03-01", "F", 1, 999, "Barrow"),
        _d(8, 2, "2025-03-01", "P", 1, 999, "Maltby"),
    ]
    _check(66, 0, (rows,), 130)
    _check(66, 0, (rows[:2],), 0)


def test_66_1_positive_differences() -> None:
    rows = [
        _d(1, 1, "2025-01-01", "P", 10, 0, "Hopfield"),
        _d(2, 1, "2025-01-01", "F", 3, 0, "Hopfield"),
        _d(3, 1, "2026-01-01", "P", 1, 0, "Hopfield"),
        _d(4, 2, "2025-01-01", "P", 2, 0, "Maltby"),
        _d(5, 2, "2025-01-01", "F", 5, 0, "Maltby"),
        _d(6, 3, "2025-01-01", "K", 100, 0, "Barrow"),
        _d(7, 4, "2025-01-01", "P", -1, 0, "Kilnsey"),
    ]
    _check(66, 1, (rows,), 8)
    _check(66, 1, ([],), 0)


def test_66_2_days_without_kilnsey() -> None:
    rows = [
        _d(1, 1, "2025-01-01", "F", 1, 0, "Hopfield"),
        _d(2, 1, "2025-01-02", "F", 1, 0, "Maltby"),
        _d(3, 1, "2025-01-02", "S", 1, 0, "Kilnsey"),
        _d(4, 1, "2025-01-03", "C", 1, 0, "Barrow"),
        _d(5, 1, "2025-01-03", "K", 1, 0, "Barrow"),
        _d(6, 1, "2024-12-31", "F", 1, 0, "Hopfield"),
        _d(7, 1, "2026-01-01", "F", 1, 0, "Hopfield"),
        _d(8, 1, "2025-12-31", "F", 1, 0, "Kilnsey"),
    ]
    _check(66, 2, (rows,), 2)


def test_66_3_rows_before_half_day() -> None:
    rows = [
        _d(1, 1, "2025-01-01", "F", 2, 0, "Hopfield"),
        _d(2, 1, "2025-01-02", "F", 3, 0, "Hopfield"),
        _d(3, 1, "2025-01-02", "S", -1, 0, "Hopfield"),
        _d(4, 1, "2025-01-03", "F", 4, 0, "Hopfield"),
        _d(5, 2, "2025-01-01", "F", 1, 0, "Maltby"),
        _d(6, 2, "2024-12-31", "F", 1, 0, "Barrow"),
        _d(7, 2, "2025-01-02", "F", 1, 0, "Kilnsey"),
    ]
    _check(66, 3, (rows,), 2)
    zero_total = [
        _d(1, 1, "2025-01-01", "F", 5, 0, "Hopfield"),
        _d(2, 1, "2025-01-02", "F", -5, 0, "Hopfield"),
        _d(3, 2, "2024-01-01", "F", 1, 0, "Maltby"),
    ]
    _check(66, 3, (zero_total,), 0)


def test_67_0_distinct_charges() -> None:
    rows = [
        _d(1, 1, "2025-01-01", "F", 2, 500, "Crag"),
        _d(2, 1, "2025-01-01", "A", 6, -500, "Crag"),
        _d(3, 1, "2025-01-01", "F", 4, 500, "Crag"),
        _d(4, 1, "2025-01-01", "A", 3, 0, "Crag"),
        _d(5, 1, "2025-01-01", "F", 1, 7, "Crag"),
        _d(6, 1, "2025-01-01", "F", 7, 8, "Crag"),
        _d(7, 1, "2025-01-01", "B", 3, 9, "Crag"),
        _d(8, 1, "2025-01-01", "F", 3, 10, "Ledge"),
    ]
    _check(67, 0, ([(1, "2024-01-01", 0, "Elmfield")], rows), 3)


def test_67_1_ward_gaps() -> None:
    parents = [
        (1, "2024-01-01", 1000, "Elmfield"),
        (2, "2024-01-01", -200, "Elmfield"),
        (3, "2024-01-01", 500, "Fernside"),
        (4, "2024-01-01", 0, "Glenrock"),
    ]
    rows = [
        _d(1, 1, "2025-01-01", "B", 1, 300, "Crag"),
        _d(2, 1, "2025-01-01", "A", 1, 999, "Crag"),
        _d(3, 2, "2025-01-01", "L", 1, 100, "Ledge"),
        _d(4, 4, "2025-01-01", "T", 1, -50, "Summit"),
    ]
    _check(67, 1, (parents, rows), 950)


def test_67_2_whole_months() -> None:
    parents = [(1, "2024-01-31", 0, "Elmfield"), (2, "2024-03-15", 0, "Fernside")]
    rows = [
        _d(1, 1, "2024-02-29", "B", 1, 0, "Crag"),
        _d(2, 1, "2024-03-30", "L", 1, 0, "Crag"),
        _d(3, 1, "2025-01-31", "B", 1, 0, "Crag"),
        _d(4, 1, "2024-05-01", "T", 1, 0, "Crag"),
        _d(5, 1, "2024-01-15", "B", 1, 0, "Crag"),
        _d(6, 2, "2024-03-15", "L", 1, 0, "Crag"),
        _d(7, 2, "2024-04-14", "B", 1, 0, "Crag"),
        _d(8, 2, "2024-04-15", "B", 1, 0, "Crag"),
    ]
    _check(67, 2, (parents, rows), 15)
    _check(67, 2, (parents, [_d(1, 1, "2024-02-28", "B", 1, 0, "Crag")]), 0)


def test_67_3_sessions_after_break_even() -> None:
    parents = [
        (1, "2024-01-01", 100, "Elmfield"),
        (2, "2024-01-01", 0, "Elmfield"),
        (3, "2024-01-01", 50, "Fernside"),
        (4, "2024-01-01", 10, "Glenrock"),
        (5, "2024-01-01", 10, "Holloway"),
    ]
    rows = [
        _d(5, 1, "2025-01-02", "B", 1, 60, "Crag"),
        _d(9, 1, "2025-01-01", "A", 1, 30, "Crag"),
        _d(3, 1, "2025-01-02", "F", 1, -20, "Ledge"),
        _d(7, 1, "2025-01-03", "B", 1, 50, "Crag"),
        _d(8, 1, "2025-01-04", "B", 1, 10, "Crag"),
        _d(10, 2, "2025-01-01", "B", 1, 10, "Crag"),
        _d(11, 2, "2025-01-02", "B", 1, 10, "Crag"),
        _d(12, 3, "2025-01-01", "B", 1, 10, "Crag"),
        _d(13, 4, "2025-01-01", "B", 1, 10, "Crag"),
        _d(14, 4, "2025-01-02", "B", 1, -10, "Crag"),
    ]
    _check(67, 3, (parents, rows), 2)


@pytest.mark.parametrize(
    ("cents", "expected"),
    [([10, 15], 13), ([-10, -15], -13), ([1, 2], 2), ([-1, -1, 0], -1), ([7, 8, 9], 8), ([], 0)],
)
def test_68_0_rounded_average(cents: list[int], expected: int) -> None:
    rows = [_d(i, 1, "2025-01-01", "S", 2 + i % 7, c, "Saltgate") for i, c in enumerate(cents)]
    rows += [
        _d(100, 1, "2025-01-01", "S", 1, 999, "Saltgate"),
        _d(101, 1, "2025-01-01", "S", 9, 999, "Saltgate"),
        _d(102, 1, "2025-01-01", "S", 5, 999, "Wolds"),
        _d(103, 1, "2025-01-01", "P", 5, 999, "Saltgate"),
    ]
    _check(68, 0, (rows,), expected)


def test_68_1_largest_absolute_difference() -> None:
    rows = [
        _d(1, 1, "2025-01-01", "S", 5, 0, "Highmoor"),
        _d(2, 1, "2025-01-01", "W", 2, 0, "Highmoor"),
        _d(3, 1, "2025-01-01", "W", 7, 0, "Lowfell"),
        _d(4, 1, "2025-01-01", "S", -2, 0, "Ridgeway"),
        _d(5, 1, "2025-01-01", "X", 50, 0, "Wolds"),
    ]
    _check(68, 1, (rows,), 7)
    _check(68, 1, ([],), 0)


def test_68_2_gap_days() -> None:
    rows = [
        _d(1, 1, "2024-02-27", "S", 1, 0, "Highmoor"),
        _d(2, 1, "2024-03-02", "S", 1, 0, "Highmoor"),
        _d(3, 2, "2024-03-02", "S", 1, 0, "Highmoor"),
        _d(4, 1, "2024-02-28", "P", 1, 0, "Highmoor"),
        _d(5, 1, "2024-02-29", "S", 1, 0, "Wolds"),
    ]
    _check(68, 2, (rows,), 3)
    year_end = [
        _d(1, 1, "2024-12-31", "S", 1, 0, "Highmoor"),
        _d(2, 1, "2025-01-02", "S", 1, 0, "Highmoor"),
    ]
    _check(68, 2, (year_end,), 1)
    _check(68, 2, ([_d(1, 1, "2023-03-01", "S", 1, 0, "Highmoor")],), 0)
    _check(68, 2, ([],), 0)
    long_span = [
        _d(1, 1, "1999-12-31", "S", 1, 0, "Highmoor"),
        _d(2, 1, "2100-03-01", "S", 1, 0, "Highmoor"),
    ]
    _check(68, 2, (long_span,), (date(2100, 3, 1) - date(1999, 12, 31)).days + 1 - 2)


def test_68_3_total_increases() -> None:
    rows = [
        _d(2, 1, "2025-01-01", "S", 5, 0, "Wolds"),
        _d(1, 1, "2025-01-01", "S", 3, 0, "Wolds"),
        _d(3, 1, "2025-01-02", "S", 3, 0, "Wolds"),
        _d(4, 1, "2025-01-03", "S", -1, 0, "Wolds"),
        _d(6, 1, "2025-01-03", "P", 100, 0, "Wolds"),
        _d(5, 1, "2025-01-04", "S", 4, 0, "Wolds"),
        _d(7, 2, "2025-01-01", "S", 10, 0, "Wolds"),
    ]
    _check(68, 3, (rows,), 7)


def test_unknown_question() -> None:
    with pytest.raises(ValueError):
        answer(66, 4, ([],))
    with pytest.raises(ValueError):
        answer(69, 0, ([],))
