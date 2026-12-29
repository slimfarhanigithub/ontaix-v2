"""Tests of the SQLite reference answers on small invented populations."""

import pytest

from trial.pipeline_eight_sqlite import answer


def _row(
    rid: int, entity: int, day: str, code: str, qty: int, cents: int, place: str, note: str | None = None
) -> tuple:
    return (rid, entity, day, code, qty, cents, note, place, False)


def _both(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    forward = answer(domain, index, visible)
    backward = answer(domain, index, tuple(list(reversed(table)) for table in visible))
    assert forward == backward
    assert type(forward) is int
    return forward


def test_54_0_gap_between_max_and_min_with_negative() -> None:
    rows = [
        _row(1, 1, "2024-01-01", "Q", 6, 500, "Clover"),
        _row(2, 2, "2024-01-02", "Q", 8, -200, "Linden"),
        _row(3, 3, "2024-01-03", "Q", 5, -900, "Clover"),
        _row(4, 4, "2024-01-04", "Q", 9, 9000, "Sage"),
        _row(5, 5, "2024-01-05", "H", 9, 9000, "Clover"),
    ]
    assert _both(54, 0, (rows,)) == 700
    assert _both(54, 0, (rows[:1],)) == 0
    assert _both(54, 0, ([],)) == 0


def test_54_1_exact_average_comparison_and_ties() -> None:
    rows = [
        # Hive 1: Clover mean 5/2, Heather mean 2: counted.
        _row(1, 1, "2024-01-01", "H", 2, 0, "Clover"),
        _row(2, 1, "2024-01-02", "H", 3, 0, "Clover"),
        _row(3, 1, "2024-01-03", "H", 2, 0, "Heather"),
        # Hive 2: Clover mean 2, Heather mean 2: tie, not counted.
        _row(4, 2, "2024-01-01", "H", 1, 0, "Clover"),
        _row(5, 2, "2024-01-01", "H", 3, 0, "Clover"),
        _row(6, 2, "2024-01-01", "H", 2, 0, "Heather"),
        # Hive 3: Clover only.
        _row(7, 3, "2024-01-01", "H", 9, 0, "Clover"),
        # Hive 4: Clover -1, Heather mean -3/2: counted.
        _row(8, 4, "2024-01-01", "H", -1, 0, "Clover"),
        _row(9, 4, "2024-01-01", "H", -1, 0, "Heather"),
        _row(10, 4, "2024-01-01", "H", -2, 0, "Heather"),
    ]
    assert _both(54, 1, (rows,)) == 2


def test_54_2_spans_across_leap_day_and_year() -> None:
    rows = [
        _row(1, 1, "2024-02-28", "H", 1, 0, "Clover"),
        _row(2, 1, "2024-03-01", "H", 1, 0, "Sage"),
        _row(3, 2, "2023-12-31", "H", 1, 0, "Linden"),
        _row(4, 2, "2024-01-02", "H", 1, 0, "Linden"),
        _row(5, 3, "2024-05-05", "H", 1, 0, "Heather"),
    ]
    assert _both(54, 2, (rows,)) == 4
    assert _both(54, 2, ([],)) == 0


def test_54_3_count_strictly_above_sage_mean() -> None:
    rows = [
        _row(1, 1, "2024-01-01", "H", 1, 0, "Sage"),
        _row(2, 1, "2024-01-01", "H", 2, 0, "Sage"),
        _row(3, 1, "2024-01-01", "H", 4, 0, "Sage"),
        _row(4, 1, "2024-01-01", "H", -1, 0, "Sage"),
        _row(5, 1, "2024-01-01", "H", 99, 0, "Clover"),
    ]
    # Mean 6/4 = 1.5: rows 2 and 4 are above.
    assert _both(54, 3, (rows,)) == 2
    assert _both(54, 3, (rows[4:],)) == 0


def test_55_questions() -> None:
    parents = [
        (1, "2026-03-03", 1000, "Harbour"),
        (2, "2026-03-10", -300, "Old Town"),
        (3, "2026-04-01", 500, "Harbour"),
        (4, "2026-04-02", 200, "Riverside"),
    ]
    details = [
        _row(10, 1, "2026-03-28", "S", 60, 400, "Saffron"),
        _row(11, 1, "2026-04-02", "S", 40, 100, "Juniper"),
        _row(12, 2, "2027-03-15", "S", 150, 250, "Fennel"),
        _row(13, 2, "2026-03-11", "V", 10, 900, "Saffron"),
        _row(14, 3, "2026-04-30", "S", 120, -50, "Saffron"),
        _row(15, 3, "2026-04-30", "S", -30, 300, "Fennel"),
        _row(16, 3, "2026-04-15", "F", 5, 10, "Saffron"),
    ]
    visible = (parents, details)
    # Guests: booking 1 = 100, booking 2 = 150, booking 3 = 90.
    assert _both(55, 0, visible) == 700
    # Overall mean 1400/4 = 350; Harbour 750, Old Town -300, Riverside 200.
    assert _both(55, 1, visible) == 1
    # Same month: services 10, 14, 15 and 16 (service 13 is Voided).
    assert _both(55, 2, visible) == 4
    # Saffron Served mean (400 - 50) / 2 = 175; Harbour Served above: 10 and 15.
    assert _both(55, 3, visible) == 2
    assert _both(55, 3, (parents, details[1:4])) == 0


def test_56_questions() -> None:
    rows = [
        _row(1, 1, "2024-03-01", "T", 5, -20, "Shingle"),
        _row(2, 1, "2024-03-02", "T", 41, 900, "Shingle"),
        _row(3, 2, "2024-03-03", "X", 10, 800, "Shingle"),
        _row(4, 2, "2024-03-31", "L", 40, -10, "Shingle"),
        _row(5, 3, "2024-03-02", "L", 1, 300, "Saltmarsh"),
        _row(6, 3, "2024-03-01", "T", 1, 1000, "Saltmarsh"),
        _row(7, 3, "2024-03-20", "X", 1, 5000, "Saltmarsh"),
    ]
    assert _both(56, 0, (rows,)) == -10
    # Totals: 880, 790, 6300; mean 7970/3: one vessel above.
    assert _both(56, 1, (rows,)) == 1
    # Window from 2024-03-02 to 2024-03-31: row 5 only.
    assert _both(56, 2, (rows,)) == 300
    # Delayed mean (300 - 10) / 2 = 145: rows 2, 3, 5, 6, 7.
    assert _both(56, 3, (rows,)) == 5
    assert _both(56, 3, ([],)) == 0


def test_unknown_question_raises() -> None:
    with pytest.raises(ValueError):
        answer(54, 4, ([],))
    with pytest.raises(ValueError):
        answer(57, 0, ([],))
