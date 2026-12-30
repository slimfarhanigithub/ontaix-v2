"""Tests of the plain Python reference on small invented rows."""

import importlib.util
from datetime import date, timedelta
from pathlib import Path
from types import ModuleType

import pytest

MODULE_PATH = Path(__file__).resolve().parents[1] / "trial" / "pipeline_fourteen_python.py"


def _load() -> ModuleType:
    spec = importlib.util.spec_from_file_location("pipeline_fourteen_python_under_test", MODULE_PATH)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


REF = _load()


def _d72(i, sample, day, code, qty, cents, note, place):
    return (i, sample, day, code, qty, cents, note, place, note is None)


def _d74(i, lamp, day, code, qty, cents, note, place):
    held = note is not None and "HOLD" in note.split("\n")
    return (i, lamp, day, code, qty, cents, note, place, held)


def _both(domain, index, visible):
    forward = REF.answer(domain, index, visible)
    backward = REF.answer(domain, index, tuple(list(reversed(table)) for table in visible))
    assert forward == backward
    assert type(forward) is int
    return forward


def test_unknown_question_raises():
    with pytest.raises(ValueError):
        REF.answer(72, 4, ([],))
    with pytest.raises(ValueError):
        REF.answer(75, 0, ([],))


def test_72_0_note_length_and_absence():
    rows = [
        _d72(1, 1, "2024-01-01", "F", 3, 0, "", "Garnet"),
        _d72(2, 1, "2024-01-01", "R", -2, 0, "x" * 15, "Jasper"),
        _d72(3, 1, "2024-01-01", "F", 100, 0, "x" * 16, "Jasper"),
        _d72(4, 1, "2024-01-01", "F", 100, 0, None, "Garnet"),
        _d72(5, 1, "2024-01-01", "S", 100, 0, "a", "Garnet"),
        _d72(6, 1, "2024-01-01", "F", 100, 0, "a", "Cobalt"),
        _d72(7, 1, "2024-01-01", "R", 7, 0, "   ", "Garnet"),
    ]
    assert _both(72, 0, (rows,)) == 8


def test_72_1_rates_and_ties():
    rows = [
        _d72(1, 1, "2024-01-01", "F", 1, 0, None, "Beryl"),
        _d72(2, 1, "2024-01-01", "S", 1, 0, None, "Beryl"),
        _d72(3, 1, "2024-01-01", "F", 1, 0, None, "Cobalt"),
        _d72(4, 1, "2024-01-01", "S", 1, 0, None, "Cobalt"),
        _d72(5, 1, "2024-01-01", "F", 1, 0, None, "Garnet"),
        _d72(6, 1, "2024-01-01", "P", 1, 0, None, "Jasper"),
    ]
    assert _both(72, 1, (rows,)) == 1
    assert _both(72, 1, (rows[2:],)) == 0


def test_72_2_same_calendar_date():
    rows = [
        _d72(1, 1, "2024-03-05", "P", 1, 0, None, "Cobalt"),
        _d72(2, 1, "2024-03-05", "S", 1, 0, None, "Cobalt"),
        _d72(3, 1, "2024-03-06", "F", 1, 0, None, "Beryl"),
        _d72(4, 1, "2024-02-29", "F", 1, 0, None, "Beryl"),
        _d72(5, 1, "2025-03-05", "V", 1, 0, None, "Cobalt"),
        _d72(6, 1, "2025-03-05", "F", 1, 0, None, "Garnet"),
        _d72(7, 1, "2025-03-06", "F", 1, 0, None, "Jasper"),
        _d72(8, 1, "2025-03-07", "F", 1, 0, None, "Cobalt"),
        _d72(9, 1, "2025-02-28", "F", 1, 0, None, "Beryl"),
        _d72(10, 1, "2023-03-07", "F", 1, 0, None, "Beryl"),
    ]
    assert _both(72, 2, (rows,)) == 3


def test_72_3_ties_at_largest_count():
    rows = [
        _d72(1, 1, "2024-01-01", "P", 1, 10, None, "Beryl"),
        _d72(2, 1, "2024-01-01", "S", 1, -3, None, "Cobalt"),
        _d72(3, 2, "2024-01-01", "F", 1, 5, None, "Beryl"),
        _d72(4, 2, "2024-01-01", "R", 1, 7, None, "Beryl"),
        _d72(5, 3, "2024-01-01", "F", 1, 100, None, "Beryl"),
        _d72(6, 3, "2024-01-01", "F", 1, 100, None, "Beryl"),
    ]
    assert _both(72, 3, (rows,)) == 19


def _p73(i, pledge, day, code, tins, cents, hall):
    return (i, pledge, day, code, tins, cents, None, hall, True)


def test_73_0_remainders():
    parents = [(1, "2023-01-01", 100, "Bramley")]
    details = [
        _p73(1, 1, "2020-01-01", "D", 2, 1234, "Pavilion"),
        _p73(2, 1, "2025-12-31", "C", 3, -1299, "Lyceum"),
        _p73(3, 1, "2022-06-01", "D", 5, 1250, "Grange"),
        _p73(4, 1, "2019-12-31", "D", 6, 1277, "Pavilion"),
        _p73(5, 1, "2026-01-01", "C", 6, 1277, "Pavilion"),
        _p73(6, 1, "2023-05-01", "D", 1, 1277, "Pavilion"),
        _p73(7, 1, "2023-05-01", "K", 9, 1277, "Pavilion"),
        _p73(8, 1, "2023-05-01", "R", 9, 1277, "Grange"),
    ]
    assert _both(73, 0, (parents, details)) == 183


def test_73_1_halls_to_reach_half():
    parents = [
        (1, "2023-01-01", 0, "Abbotsford"),
        (2, "2023-01-01", 0, "Bramley"),
        (3, "2023-01-01", 0, "Chesham"),
    ]
    details = [
        _p73(1, 1, "2023-01-02", "D", 6, 0, "Grange"),
        _p73(2, 1, "2023-01-02", "D", 3, 0, "Pavilion"),
        _p73(3, 1, "2023-01-02", "D", 3, 0, "Lyceum"),
        _p73(4, 2, "2023-01-02", "D", 4, 0, "Grange"),
        _p73(5, 2, "2023-01-02", "D", 4, 0, "Pavilion"),
        _p73(6, 2, "2023-01-02", "D", 4, 0, "Lyceum"),
        _p73(7, 3, "2023-01-02", "D", -5, 0, "Grange"),
        _p73(8, 3, "2023-01-02", "K", 50, 0, "Grange"),
    ]
    assert _both(73, 1, (parents, details)) == 3


def test_73_2_working_days():
    parents = [(1, "2025-01-03", 0, "Bramley"), (2, "2025-02-01", 0, "Chesham")]
    details = [
        _p73(1, 1, "2025-01-10", "D", 1, 0, "Lyceum"),
        _p73(2, 2, "2025-01-15", "D", 1, 0, "Lyceum"),
        _p73(3, 1, "2025-01-10", "D", 1, 0, "Grange"),
        _p73(4, 1, "2025-01-10", "C", 1, 0, "Lyceum"),
    ]
    assert _both(73, 2, (parents, details)) == 5


def test_73_2_matches_day_by_day_count():
    start = date(2019, 1, 1)
    for gap in range(0, 30):
        for offset in range(7):
            a = start + timedelta(days=offset)
            b = a + timedelta(days=gap)
            expected = sum(1 for n in range(1, gap + 1) if (a + timedelta(days=n)).isoweekday() <= 5)
            assert REF._working_days_after(a, b) == expected


def test_73_3_single_minus_multi_hall():
    parents = [
        (1, "2023-01-01", 100, "Bramley"),
        (2, "2023-01-01", -40, "Bramley"),
        (3, "2023-01-01", 70, "Chesham"),
        (4, "2023-01-01", 1000, "Chesham"),
    ]
    details = [
        _p73(1, 1, "2023-01-02", "K", 1, 0, "Grange"),
        _p73(2, 1, "2023-01-02", "X", 1, 0, "Grange"),
        _p73(3, 2, "2023-01-02", "D", 1, 0, "Lyceum"),
        _p73(4, 3, "2023-01-02", "D", 1, 0, "Lyceum"),
        _p73(5, 3, "2023-01-02", "R", 1, 0, "Pavilion"),
    ]
    assert _both(73, 3, (parents, details)) == -10


def test_74_0_seldom_visited_lamps():
    rows = [
        _d74(1, 1, "2023-02-01", "W", 1, 500, None, "Eskdale"),
        _d74(2, 1, "2023-03-01", "E", 1, 1, None, "Arden"),
        _d74(3, 1, "2024-02-01", "P", 1, 300, None, "Arden"),
        _d74(4, 1, "2024-03-01", "E", 1, 1, None, "Arden"),
        _d74(5, 1, "2024-04-01", "I", 1, 1, None, "Belmont"),
        _d74(6, 2, "2022-12-31", "P", 1, -50, None, "Dalton"),
        _d74(7, 2, "2023-01-01", "W", 1, 900, None, "Dalton"),
        _d74(8, 3, "2023-01-01", "E", 1, 1000, None, "Cranford"),
    ]
    assert _both(74, 0, (rows,)) == 1350


def test_74_1_quarter_of_lamps_replaced():
    rows = [_d74(i, i, "2024-06-01", "E", 1, 0, None, "Arden") for i in range(1, 5)]
    rows += [_d74(10 + i, i, "2023-06-01", "E", 1, 0, None, "Belmont") for i in range(1, 6)]
    rows += [
        _d74(20, 1, "2023-01-01", "P", 1, 0, None, "Arden"),
        _d74(21, 1, "2024-12-31", "P", 1, 0, None, "Belmont"),
        _d74(22, 1, "2022-12-31", "P", 1, 0, None, "Cranford"),
        _d74(23, 1, "2024-01-01", "E", 1, 0, None, "Cranford"),
        _d74(24, 1, "2025-01-01", "P", 1, 0, None, "Dalton"),
        _d74(25, 7, "2024-12-31", "P", 1, 0, None, "Eskdale"),
    ]
    assert _both(74, 1, (rows,)) == 2


def test_74_2_spread_of_last_days():
    rows = [
        _d74(1, 1, "2025-01-10", "P", 1, 0, None, "Arden"),
        _d74(2, 1, "2025-03-01", "P", 1, 0, None, "Arden"),
        _d74(3, 1, "2025-02-01", "P", 1, 0, None, "Belmont"),
        _d74(4, 1, "2025-12-31", "E", 1, 0, None, "Cranford"),
        _d74(5, 1, "2026-01-01", "P", 1, 0, None, "Dalton"),
    ]
    assert _both(74, 2, (rows,)) == 28
    assert _both(74, 2, (rows[:2],)) == 0


def test_74_3_first_n_replaced():
    rows = [
        _d74(1, 1, "2023-01-01", "E", 1, 0, "x\nHOLD", "Dalton"),
        _d74(2, 1, "2023-01-02", "I", 1, 0, "HOLD", "Dalton"),
        _d74(3, 1, "2023-01-02", "I", 1, 0, "hold", "Dalton"),
        _d74(4, 1, "2023-01-02", "I", 1, 0, "HOLD", "Arden"),
        _d74(20, 1, "2024-01-05", "P", 1, 7, None, "Dalton"),
        _d74(10, 1, "2024-01-05", "P", 1, -3, None, "Dalton"),
        _d74(5, 1, "2024-01-01", "P", 1, 100, None, "Dalton"),
        _d74(6, 1, "2024-01-01", "W", 1, 1000, None, "Dalton"),
    ]
    assert _both(74, 3, (rows,)) == 97
    assert _both(74, 3, (rows[4:],)) == 0
