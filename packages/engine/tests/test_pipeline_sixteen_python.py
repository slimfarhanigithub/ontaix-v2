"""Tests of the plain Python reference of the sixteenth pipeline study, on small invented rows."""

import importlib.util
from pathlib import Path

import pytest

_PATH = Path(__file__).resolve().parents[1] / "trial" / "pipeline_sixteen_python.py"
_SPEC = importlib.util.spec_from_file_location("pipeline_sixteen_python_under_test", _PATH)
_MODULE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MODULE)
answer = _MODULE.answer


def _tram(i, car, day, code, riders, cents, stop, note="x"):
    return (i, car, day, code, riders, cents, note, stop, note is None)


def _shear(i, flock, day, code, fleece, wool, shed, note="ok"):
    return (i, flock, day, code, fleece, wool, note, shed, note is None or note.strip(" \t") == "")


def _loan(i, card, day, code, volumes, cents, branch, note=None):
    return (i, card, day, code, volumes, cents, note, branch, note == "HOLD")


TRAM = [
    _tram(1, 10, "2024-01-05", "D", 10, 100, "Tanner"),
    _tram(2, 10, "2024-01-31", "B", 7, -30, "Tanner"),
    _tram(3, 10, "2024-01-31", "W", 6, 999, "Weaver"),
    _tram(4, 20, "2024-02-29", "D", 4, 50, "Tanner"),
    _tram(5, 20, "2024-02-10", "R", 9, 70, "Weaver"),
    _tram(6, 20, "2024-02-10", "T", -2, 5, "Weaver"),
]

PARENTS = [
    (1, "2021-01-01", 1000, "Allendale"),
    (2, "2021-01-10", 500, "Bowmont"),
    (3, "2022-05-05", 499, "Coquet"),
    (4, "2021-01-10", -100, "Derwent"),
]
SHEAR = [
    _shear(1, 1, "2021-03-01", "S", 10, 200, "Sheepwash", note=" \t"),
    _shear(2, 1, "2021-02-28", "B", 5, 300, "Lowfold"),
    _shear(3, 2, "2025-10-31", "G", 0, -40, "Sheepwash"),
    _shear(4, 2, "2021-01-20", "R", 15, 1000, "Lowfold"),
    _shear(5, 3, "2023-01-01", "B", -10, 77, "Hilltop"),
    _shear(6, 2, "2025-11-01", "S", 3, 11, "Lowfold"),
]

LOANS = [
    _loan(1, 1, "2020-07-01", "O", 1, 50, "Northgate"),
    _loan(2, 1, "2020-12-15", "L", 2, -5, "Eastgate"),
    _loan(3, 2, "2021-01-10", "L", 1, 20, "Eastgate"),
    _loan(4, 2, "2025-06-30", "I", 5, 0, "Westgate"),
    _loan(5, 3, "2025-07-01", "O", 1, 900, "Eastgate"),
    _loan(6, 3, "2026-12-01", "N", 9, 0, "Riverside"),
    _loan(7, 4, "2022-03-01", "R", 3, 0, "Southgate"),
    _loan(8, 5, "2022-02-01", "O", 1, 8, "Southgate"),
]


@pytest.mark.parametrize(
    ("domain", "index", "visible", "expected"),
    [
        (78, 0, (TRAM,), 100 - 30 + 70),
        (78, 1, (TRAM,), 3),
        (78, 2, (TRAM,), 7 + 4 + 6 + 9 - 2),
        (78, 3, (TRAM,), 999 + 50),
        (79, 0, (PARENTS, SHEAR), 200 - 40 + 77),
        (79, 1, (PARENTS, SHEAR), 10 + 3),
        (79, 2, (PARENTS, SHEAR), 3),
        (79, 3, (PARENTS, SHEAR), 200 + 300 + 11),
        (80, 0, (LOANS,), 50 - 5 + 20 + 8),
        (80, 1, (LOANS,), 8),
        (80, 2, (LOANS,), 2027),
        (80, 3, (LOANS,), 900),
    ],
)
def test_answers_on_small_rows(domain, index, visible, expected):
    assert answer(domain, index, visible) == expected
    reversed_visible = tuple(list(reversed(table)) for table in visible)
    assert answer(domain, index, reversed_visible) == expected
    assert type(answer(domain, index, visible)) is int


def test_rows_outside_the_release_are_ignored():
    outside = [*TRAM, _tram(9, 10, "2024-01-31", "D", 50, 5000, "Elsewhere")]
    assert answer(78, 0, (outside,)) == answer(78, 0, (TRAM,))


def test_tram_ties_keep_the_smallest_tramcar_as_leader():
    rows = [_tram(1, 7, "2020-01-01", "D", 5, 1, "Cooper"), _tram(2, 3, "2020-01-02", "D", 5, 2, "Cooper")]
    rows.append(_tram(3, 3, "2020-01-03", "D", 1, 40, "Fletcher"))
    rows.append(_tram(4, 9, "2020-01-03", "D", 2, 8, "Fletcher"))
    assert answer(78, 3, (rows,)) == 40


def test_twelve_largest_fines_cut_ties():
    rows = [_loan(i, i, "2021-01-01", "L", 1, 10, "Northgate") for i in range(15)]
    assert answer(80, 0, (rows,)) == 120


def test_no_lost_and_no_unchecked_give_zero():
    assert answer(80, 3, ([_loan(1, 1, "2021-01-01", "O", 1, 9, "Eastgate")],)) == 0
    shear = [_shear(1, 1, "2021-03-01", "S", 10, 200, "Sheepwash", note="fine")]
    assert answer(79, 3, (PARENTS, shear)) == 0


def test_unknown_domain_or_index_raises():
    with pytest.raises(ValueError):
        answer(77, 0, ([],))
    with pytest.raises(ValueError):
        answer(78, 4, ([],))
    with pytest.raises(ValueError):
        answer(80, -1, ([],))
