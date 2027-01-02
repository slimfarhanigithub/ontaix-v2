"""Tests of the SQLite reference of the tenth multistage study, on small invented rows."""

import datetime
import importlib.util
from pathlib import Path

import pytest

MODULE_PATH = Path(__file__).resolve().parents[1] / "trial" / "pipeline_fourteen_sqlite.py"
SPEC = importlib.util.spec_from_file_location("pipeline_fourteen_sqlite_under_test", MODULE_PATH)
reference = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(reference)


def row(rid, entity, day, code, qty, cents, note, place, cond=None):
    if cond is None:
        cond = note is None
    return (rid, entity, day, code, qty, cents, note, place, cond)


def check(domain, index, visible, expected):
    value = reference.answer(domain, index, visible)
    assert type(value) is int
    assert value == expected
    reversed_visible = tuple(list(reversed(table)) for table in visible)
    assert reference.answer(domain, index, reversed_visible) == expected


def test_unknown_question_raises():
    with pytest.raises(ValueError):
        reference.answer(71, 0, ([],))
    with pytest.raises(ValueError):
        reference.answer(72, 4, ([],))


def test_72_0_note_length_and_presence():
    rows = [
        row(1, 1, "2024-01-01", "F", 3, 0, "", "Garnet"),
        row(2, 1, "2024-01-01", "R", -1, 0, "   ", "Jasper"),
        row(3, 1, "2024-01-01", "F", 10, 0, None, "Garnet"),
        row(4, 1, "2024-01-01", "F", 20, 0, "x" * 16, "Garnet"),
        row(5, 1, "2024-01-01", "F", 7, 0, "y" * 15, "Jasper"),
        row(6, 1, "2024-01-01", "S", 100, 0, "", "Garnet"),
        row(7, 1, "2024-01-01", "F", 100, 0, "", "Cobalt"),
    ]
    check(72, 0, (rows,), 3 - 1 + 7)
    check(72, 0, ([],), 0)


def test_72_1_rates_against_beryl():
    rows = [
        row(1, 1, "2024-01-01", "F", 1, 0, None, "Beryl"),
        row(2, 1, "2024-01-01", "S", 1, 0, None, "Beryl"),
        row(3, 1, "2024-01-01", "F", 1, 0, None, "Cobalt"),
        row(4, 1, "2024-01-01", "F", 1, 0, None, "Cobalt"),
        row(5, 1, "2024-01-01", "S", 1, 0, None, "Cobalt"),
        row(6, 1, "2024-01-01", "F", 1, 0, None, "Garnet"),
        row(7, 1, "2024-01-01", "S", 1, 0, None, "Garnet"),
        row(8, 1, "2024-01-01", "P", 1, 0, None, "Jasper"),
    ]
    check(72, 1, (rows,), 1)
    no_beryl_rate = [r for r in rows if r[7] != "Beryl"]
    check(72, 1, (no_beryl_rate,), 0)


def test_72_2_matching_dates_across_benches():
    rows = [
        row(1, 1, "2024-03-05", "P", 1, 0, None, "Cobalt"),
        row(2, 1, "2024-03-05", "S", 1, 0, None, "Garnet"),
        row(3, 1, "2025-03-05", "V", 1, 0, None, "Cobalt"),
        row(4, 1, "2025-03-05", "F", 1, 0, None, "Jasper"),
        row(5, 1, "2025-03-06", "F", 1, 0, None, "Cobalt"),
        row(6, 1, "2024-03-06", "F", 1, 0, None, "Beryl"),
        row(7, 1, "2025-03-07", "F", 1, 0, None, "Cobalt"),
        row(8, 1, "2023-03-07", "F", 1, 0, None, "Cobalt"),
        row(9, 1, "2024-02-29", "F", 1, 0, None, "Cobalt"),
        row(10, 1, "2025-02-28", "F", 1, 0, None, "Cobalt"),
    ]
    check(72, 2, (rows,), 3)


def test_72_3_ties_at_largest_distinct_count():
    rows = [
        row(1, 1, "2024-01-01", "P", 1, 100, None, "Cobalt"),
        row(2, 1, "2024-01-01", "S", 1, -30, None, "Beryl"),
        row(3, 2, "2024-01-01", "F", 1, 5, None, "Cobalt"),
        row(4, 2, "2024-01-01", "R", 1, 7, None, "Cobalt"),
        row(5, 3, "2024-01-01", "F", 1, 1000, None, "Cobalt"),
        row(6, 3, "2024-01-01", "F", 1, 1000, None, "Cobalt"),
    ]
    check(72, 3, (rows,), 100 - 30 + 5 + 7)


def test_73_0_remainders():
    pledges = [(1, "2023-01-01", 0, "Bramley")]
    parcels = [
        row(1, 1, "2020-01-01", "D", 2, 1234, None, "Pavilion"),
        row(2, 1, "2025-12-31", "C", 9, -1234, None, "Grange"),
        row(3, 1, "2026-01-01", "D", 9, 1299, None, "Pavilion"),
        row(4, 1, "2019-12-31", "D", 9, 1299, None, "Pavilion"),
        row(5, 1, "2023-05-01", "D", 1, 1299, None, "Pavilion"),
        row(6, 1, "2023-05-01", "K", 9, 1299, None, "Lyceum"),
        row(7, 1, "2023-05-01", "R", 9, 1299, None, "Lyceum"),
        row(8, 1, "2023-05-01", "C", 3, -5, None, "Lyceum"),
    ]
    check(73, 0, (pledges, parcels), 34 + 34 + 5)


def test_73_1_halls_reaching_half():
    pledges = [
        (1, "2024-01-01", 0, "Abbotsford"),
        (2, "2024-01-01", 0, "Bramley"),
        (3, "2024-01-01", 0, "Chesham"),
    ]
    parcels = [
        row(1, 1, "2024-02-01", "D", 5, 0, None, "Grange"),
        row(2, 1, "2024-02-01", "D", 3, 0, None, "Pavilion"),
        row(3, 1, "2024-02-01", "D", 2, 0, None, "Lyceum"),
        row(4, 2, "2024-02-01", "D", 4, 0, None, "Grange"),
        row(5, 2, "2024-02-01", "D", 3, 0, None, "Pavilion"),
        row(6, 2, "2024-02-01", "D", 3, 0, None, "Lyceum"),
        row(7, 2, "2024-02-01", "C", 100, 0, None, "Lyceum"),
        row(8, 3, "2024-02-01", "D", -4, 0, None, "Grange"),
    ]
    check(73, 1, (pledges, parcels), 1 + 2)


def _weekdays_between(start: str, end: str) -> int:
    first = datetime.date.fromisoformat(start)
    last = datetime.date.fromisoformat(end)
    count = 0
    day = first + datetime.timedelta(days=1)
    while day <= last:
        if day.isoweekday() <= 5:
            count += 1
        day += datetime.timedelta(days=1)
    return count


def test_73_2_working_days_against_a_day_by_day_count():
    starts = ["2019-01-01", "2024-02-28", "2024-12-27", "2025-01-04", "2025-03-07", "2025-06-30"]
    ends = ["2025-01-03", "2025-01-04", "2025-01-06", "2025-03-07", "2025-12-31"]
    pledges = [(i, start, 0, "Chesham") for i, start in enumerate(starts)]
    parcels = []
    expected = 0
    rid = 0
    for pledge_id, start in enumerate(starts):
        for end in ends:
            rid += 1
            parcels.append(row(rid, pledge_id, end, "D", 1, 0, None, "Lyceum"))
            expected += _weekdays_between(start, end)
    parcels.append(row(rid + 1, 0, "2024-06-03", "D", 1, 0, None, "Lyceum"))
    parcels.append(row(rid + 2, 0, "2025-06-03", "K", 1, 0, None, "Lyceum"))
    check(73, 2, (pledges, parcels), expected)


def test_73_3_single_minus_multi_hall():
    pledges = [
        (1, "2024-01-01", 500, "Abbotsford"),
        (2, "2024-01-01", -70, "Bramley"),
        (3, "2024-01-01", 200, "Chesham"),
        (4, "2024-01-01", 9999, "Dorrington"),
    ]
    parcels = [
        row(1, 1, "2024-02-01", "K", 1, 0, None, "Grange"),
        row(2, 1, "2024-02-01", "X", 1, 0, None, "Grange"),
        row(3, 2, "2024-02-01", "D", 1, 0, None, "Lyceum"),
        row(4, 3, "2024-02-01", "D", 1, 0, None, "Lyceum"),
        row(5, 3, "2024-02-01", "D", 1, 0, None, "Grange"),
    ]
    check(73, 3, (pledges, parcels), 500 - 70 - 200)


def test_74_0_seldom_visited_lamps_per_year():
    rows = [
        row(1, 1, "2023-01-01", "W", 1, 100, None, "Eskdale"),
        row(2, 1, "2023-02-01", "E", 1, 1, None, "Arden"),
        row(3, 1, "2022-02-01", "P", 1, 7, None, "Arden"),
        row(4, 2, "2023-01-01", "W", 1, 50, None, "Eskdale"),
        row(5, 2, "2023-01-02", "P", 1, 50, None, "Eskdale"),
        row(6, 2, "2023-01-03", "I", 1, 50, None, "Dalton"),
        row(7, 2, "2024-12-31", "P", 1, -40, None, "Belmont"),
        row(8, 3, "2025-06-01", "D", 1, 900, None, "Cranford"),
        row(9, 3, "2025-06-02", "I", 1, 900, None, "Cranford"),
    ]
    check(74, 0, (rows,), 100 + 7 - 40)


def test_74_1_zones_with_a_quarter_replaced():
    rows = [
        row(1, 1, "2023-01-01", "P", 1, 0, None, "Arden"),
        row(2, 2, "2024-01-01", "E", 1, 0, None, "Arden"),
        row(3, 3, "2024-01-01", "E", 1, 0, None, "Arden"),
        row(4, 4, "2024-12-31", "E", 1, 0, None, "Arden"),
        row(5, 1, "2024-01-01", "P", 1, 0, None, "Belmont"),
        row(6, 2, "2024-01-01", "E", 1, 0, None, "Belmont"),
        row(7, 3, "2024-01-01", "E", 1, 0, None, "Belmont"),
        row(8, 4, "2024-01-01", "E", 1, 0, None, "Belmont"),
        row(9, 5, "2024-01-01", "E", 1, 0, None, "Belmont"),
        row(10, 6, "2022-12-31", "P", 1, 0, None, "Cranford"),
        row(11, 6, "2023-06-01", "E", 1, 0, None, "Cranford"),
        row(12, 7, "2025-01-01", "P", 1, 0, None, "Dalton"),
        row(13, 8, "2024-01-01", "P", 1, 0, None, "Eskdale"),
        row(14, 8, "2024-01-02", "P", 1, 0, None, "Eskdale"),
    ]
    check(74, 1, (rows,), 2)


def test_74_2_span_of_last_days():
    rows = [
        row(1, 1, "2025-02-01", "P", 1, 0, None, "Arden"),
        row(2, 1, "2025-03-01", "P", 1, 0, None, "Arden"),
        row(3, 1, "2025-12-31", "I", 1, 0, None, "Arden"),
        row(4, 1, "2025-01-10", "P", 1, 0, None, "Dalton"),
        row(5, 1, "2026-01-10", "P", 1, 0, None, "Dalton"),
    ]
    check(74, 2, (rows,), 50)
    check(74, 2, (rows[:3],), 0)


def test_74_3_earliest_replaced_after_held_count():
    rows = [
        row(1, 1, "2023-01-01", "E", 1, 0, "x\nHOLD", "Dalton", True),
        row(2, 1, "2023-05-01", "I", 1, 0, "HOLD", "Dalton", True),
        row(3, 1, "2023-05-01", "I", 1, 0, "HOLD", "Arden", True),
        row(4, 1, "2023-05-01", "I", 1, 0, "hold", "Dalton", False),
        row(12, 1, "2024-03-01", "P", 1, 10, None, "Dalton", False),
        row(11, 1, "2024-03-01", "P", 1, -3, None, "Dalton", False),
        row(10, 1, "2024-03-02", "P", 1, 1000, None, "Dalton", False),
        row(9, 1, "2024-01-01", "W", 1, 500, None, "Dalton", False),
    ]
    check(74, 3, (rows,), 7)
    no_held = [r for r in rows if not r[8]]
    check(74, 3, (no_held,), 0)
