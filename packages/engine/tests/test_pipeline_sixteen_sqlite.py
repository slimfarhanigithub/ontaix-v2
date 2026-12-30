"""Tests of the SQLite reference of the twelfth multistage study on small hand-made rows."""

import importlib.util
from pathlib import Path

import pytest

MODULE_PATH = Path(__file__).resolve().parents[1] / "trial" / "pipeline_sixteen_sqlite.py"

TRAM_ROWS = [
    (1, 10, "2024-01-05", "B", 10, 100, None, "Tanner", True),
    (2, 10, "2024-01-31", "D", 7, 50, "", "Weaver", False),
    (3, 10, "2024-02-10", "R", 6, -20, "x", "Tanner", False),
    (4, 20, "2024-01-31", "D", 5, 30, None, "Weaver", True),
    (5, 20, "2024-01-20", "T", 5, 70, None, "Tanner", True),
    (6, 20, "2024-01-31", "W", -1, 9, None, "Weaver", True),
    (7, 30, "2024-03-01", "D", 4, 1000, None, "Cooper", True),
    (8, 40, "2024-03-02", "D", 4, 500, None, "Cooper", True),
    (9, 30, "2024-03-03", "B", 1, 77, None, "Fletcher", True),
    (10, 40, "2024-03-04", "B", 2, 5, None, "Fletcher", True),
]

FLOCK_ROWS = [
    (1, "2021-01-01", 1000, "Allendale"),
    (2, "2022-06-01", 600, "Bowmont"),
    (3, "2023-01-01", 400, "Coquet"),
]

SHEARING_ROWS = [
    (1, 1, "2021-03-01", "P", 10, 100, None, "Sheepwash", True),
    (2, 1, "2025-10-31", "S", -5, -40, "ok", "Lowfold", False),
    (3, 1, "2025-11-01", "S", 3, 999, " ", "Sheepwash", True),
    (4, 2, "2022-07-01", "G", 0, 70, "n", "Lowfold", False),
    (5, 2, "2021-02-28", "R", 5, 1, "n", "Hilltop", False),
    (6, 2, "2023-05-01", "B", 7, 20, "n", "Hilltop", False),
]

LOAN_ROWS = [
    (1, 1, "2020-07-01", "O", 2, 500, None, "Eastgate", False),
    (2, 1, "2025-06-30", "L", 1, 300, "HOLD", "Northgate", True),
    (3, 2, "2025-07-01", "L", 4, 900, None, "Northgate", False),
    (4, 3, "2022-12-15", "I", 7, 0, None, "Westgate", False),
    (5, 3, "2023-01-10", "N", 3, 0, None, "Riverside", False),
    (6, 4, "2019-02-01", "I", 9, -50, None, "Southgate", False),
    (7, 2, "2023-05-05", "O", 1, -25, None, "Northgate", False),
    (8, 5, "2024-05-05", "R", 4, 0, None, "Eastgate", False),
    (9, 1, "2024-05-06", "O", 1, 40, None, "Northgate", False),
    (10, 6, "2021-01-01", "O", 1, 123, None, "Northgate", False),
    (11, 6, "2021-01-02", "O", 1, 77, None, "Eastgate", False),
]

EXPECTED = {
    (78, 0): 1832,
    (78, 1): 5,
    (78, 2): 28,
    (78, 3): 577,
    (79, 0): 130,
    (79, 1): 8,
    (79, 2): 3,
    (79, 3): 979,
    (80, 0): 1015,
    (80, 1): 12,
    (80, 2): 2023,
    (80, 3): 123,
}


def _module():
    spec = importlib.util.spec_from_file_location("pipeline_sixteen_sqlite_under_test", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _visible(domain: int, reverse: bool) -> tuple[list[tuple], ...]:
    def order(rows: list[tuple]) -> list[tuple]:
        return list(reversed(rows)) if reverse else list(rows)

    if domain == 78:
        return (order(TRAM_ROWS),)
    if domain == 79:
        return (order(FLOCK_ROWS), order(SHEARING_ROWS))
    return (order(LOAN_ROWS),)


@pytest.mark.parametrize("reverse", [False, True])
@pytest.mark.parametrize(("domain", "index"), sorted(EXPECTED))
def test_answer_on_hand_rows(domain: int, index: int, reverse: bool) -> None:
    value = _module().answer(domain, index, _visible(domain, reverse))
    assert type(value) is int
    assert value == EXPECTED[(domain, index)]


@pytest.mark.parametrize(("domain", "index"), sorted(EXPECTED))
def test_empty_rows_give_zero_or_first_winter(domain: int, index: int) -> None:
    visible = ([], []) if domain == 79 else ([],)
    expected = 2019 if (domain, index) == (80, 2) else 0
    assert _module().answer(domain, index, visible) == expected


@pytest.mark.parametrize(("domain", "index"), [(77, 0), (78, 4), (79, -1), (80, 5)])
def test_unknown_question_raises(domain: int, index: int) -> None:
    with pytest.raises(ValueError):
        _module().answer(domain, index, ([],))
