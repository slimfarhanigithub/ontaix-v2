"""Tests of the plain Python reference of the seventeenth pipeline study on small invented rows."""

import importlib.util
from pathlib import Path

import pytest

MODULE_PATH = Path(__file__).resolve().parents[1] / "trial" / "pipeline_seventeen_python.py"


def _load():
    spec = importlib.util.spec_from_file_location("pipeline_seventeen_python_under_test", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


reference = _load()


def _row(ident, entity, day, code, quantity, cents, note=None, place="Ashby", condition=False):
    return (ident, entity, day, code, quantity, cents, note, place, condition)


def _both_orders(domain, index, visible):
    forward = reference.answer(domain, index, visible)
    backward = reference.answer(domain, index, tuple(list(reversed(table)) for table in visible))
    assert forward == backward
    assert type(forward) is int
    return forward


def test_unknown_question_raises():
    with pytest.raises(ValueError):
        reference.answer(81, 4, ([],))
    with pytest.raises(ValueError):
        reference.answer(84, 0, ([],))


def test_bells_share_of_tower_year():
    rows = [
        _row(1, 1, "2024-01-01", "R", 1, 150),
        _row(2, 1, "2024-05-01", "B", 1, 701),
        _row(3, 1, "2024-06-01", "C", 1, 149),
        _row(4, 1, "2025-01-01", "R", 1, 100),
        _row(5, 1, "2025-01-02", "A", 1, -200),
        _row(6, 1, "2024-01-01", "R", 1, 500, place="Blyth"),
    ]
    # Ashby 2024 totals 1000: 150 is exactly 15% and counts, 149 does not; Ashby 2025 totals -100.
    assert _both_orders(81, 0, (rows,)) == 2


def test_bells_tower_year_shortfall():
    rows = [
        _row(1, 1, "2024-01-01", "R", 5000, 0, place="Ashby"),
        _row(2, 2, "2024-12-31", "A", 5000, 0, place="Ashby"),
        _row(3, 1, "2024-06-01", "B", 4000, 0, place="Ashby"),
        _row(4, 1, "2024-06-01", "E", -100, 0, place="Ashby"),
        _row(5, 1, "2025-01-01", "C", 1, 0, place="Ashby"),
        _row(6, 1, "2024-03-01", "R", -10, 0, place="Blyth"),
        _row(7, 1, "2024-03-02", "R", -30, 0, place="Blyth"),
    ]
    # Ashby 2024: 0 + 0 + 1000 + 5100; Ashby 2025: 0; Blyth 2024 with largest -10: 0 + 20.
    assert _both_orders(81, 1, (rows,)) == 6120
    assert _both_orders(81, 1, ([],)) == 0


def test_bells_advent_changes():
    # Advent Sunday 2024 is 1 December; 2023 it is 3 December; 2022 it is 27 November.
    rows = [
        _row(1, 1, "2024-11-30", "R", 100, 0),
        _row(2, 1, "2024-12-01", "R", 10, 0),
        _row(3, 1, "2024-12-24", "E", -3, 0),
        _row(4, 1, "2024-12-25", "R", 100, 0),
        _row(5, 1, "2023-12-02", "R", 100, 0),
        _row(6, 1, "2022-11-27", "B", 5, 0),
        _row(7, 1, "2022-12-10", "A", 100, 0),
    ]
    assert _both_orders(81, 2, (rows,)) == 12


def test_bells_held_fee_range():
    rows = [
        _row(1, 1, "2024-01-01", "R", 1, 100, "HOLD", "Ashby", True),
        _row(2, 1, "2024-01-01", "R", 1, -50, "HOLD", "Ashby", True),
        _row(3, 1, "2024-01-01", "R", 1, 100, None, "Ashby", False),
        _row(4, 1, "2024-01-01", "R", 1, -51, None, "Ashby", False),
        _row(5, 1, "2024-01-01", "R", 1, 0, None, "Blyth", False),
        _row(6, 1, "2024-01-01", "R", 1, 7, "HOLD", "Crowle", True),
        _row(7, 1, "2024-01-01", "R", 1, 7, None, "Crowle", False),
        _row(8, 1, "2024-01-01", "R", 1, 8, None, "Crowle", False),
    ]
    assert _both_orders(81, 3, (rows,)) == 2


def test_seeds_later_year_packets():
    parents = [(1, "2023-12-31", 0, "Upland"), (2, "2024-01-01", 0, "Coastal")]
    details = [
        _row(1, 1, "2024-01-01", "D", 5, 0, place="Quince"),
        _row(2, 1, "2024-06-01", "K", -2, 0, place="Quince"),
        _row(3, 1, "2024-06-01", "V", 100, 0, place="Quince"),
        _row(4, 2, "2024-12-31", "K", 100, 0, place="Quince"),
        _row(5, 2, "2025-01-01", "K", 7, 0, place="Sorrel"),
    ]
    assert _both_orders(82, 0, (parents, details)) == 10


def test_seeds_best_biome_average():
    parents = [
        (1, "2020-01-01", 0, "Upland"),
        (2, "2020-01-01", 0, "Upland"),
        (3, "2020-01-01", 0, "Coastal"),
        (4, "2020-01-01", 0, "Wetland"),
    ]
    details = [
        _row(1, 1, "2020-02-01", "K", -5, 0, place="Quince"),
        _row(2, 3, "2020-02-01", "K", -1, 0, place="Quince"),
        _row(3, 4, "2020-02-01", "V", 50, 0, place="Quince"),
    ]
    # Upland -5 // 2 = -3, Coastal -1, Wetland 0.
    assert _both_orders(82, 1, (parents, details)) == 0
    details.append(_row(4, 4, "2020-02-01", "K", -9, 0, place="Quince"))
    assert _both_orders(82, 1, (parents, details)) == -1


def test_seeds_best_window():
    parents = [(1, "2019-01-01", 0, "Upland")]
    details = [
        _row(1, 1, "2024-01-01", "K", 5, 0, place="Quince"),
        _row(2, 1, "2024-01-30", "K", 6, 0, place="Quince"),
        _row(3, 1, "2024-01-31", "K", 7, 0, place="Quince"),
        _row(4, 1, "2024-01-15", "D", 100, 0, place="Quince"),
        _row(5, 1, "2026-12-31", "K", 50, 0, place="Quince"),
    ]
    assert _both_orders(82, 2, (parents, details)) == 50
    negative = [_row(1, 1, "2024-01-01", "K", -5, 0, place="Quince")]
    assert _both_orders(82, 2, (parents, negative)) == 0


def test_seeds_best_window_last_start_excludes_tail():
    parents = [(1, "2019-01-01", 0, "Upland")]
    details = [
        _row(1, 1, "2026-12-01", "K", 4, 0, place="Quince"),
        _row(2, 1, "2026-12-31", "K", 3, 0, place="Quince"),
    ]
    # The window starting 2 December ends 31 December and holds 3 only; no window holds both.
    assert _both_orders(82, 2, (parents, details)) == 4


def test_seeds_ranking_overlap():
    parents = [(ident, "2020-01-01", 1000 - ident, "Upland") for ident in range(1, 13)]
    details = [
        _row(1, 12, "2020-02-01", "X", 1, 500, place="Quince"),
        _row(2, 1, "2020-02-01", "V", 1, -1, place="Quince"),
    ]
    # Grant list: 1..10. Storage list: 12, then 2..10 with zero (expedition 1 is at -1, 11 is cut).
    assert _both_orders(82, 3, (parents, details)) == sum(1000 - ident for ident in range(2, 11))


def test_swims_charge_band():
    rows = [
        _row(1, 1, "2024-01-01", "A", 1, -500, place="Lido"),
        _row(2, 1, "2024-01-01", "P", 1, 1000, place="Lido"),
        _row(3, 1, "2024-01-01", "A", 1, 1500, place="Lido"),
        _row(4, 1, "2024-01-01", "P", 1, 12000, place="Lido"),
        _row(5, 1, "2024-01-01", "B", 1, 5000, place="Lido"),
    ]
    assert _both_orders(83, 0, (rows,)) == 9500


def test_swims_leading_pools():
    rows = [
        _row(1, 1, "2024-01-01", "A", 5, 0, place="Lido"),
        _row(2, 1, "2024-01-01", "A", 5, 0, place="Plunge"),
        _row(3, 1, "2024-01-01", "M", -3, 0, place="Splash"),
    ]
    # A: Lido and Plunge; M, B, P, O: every pool with 0 except Splash for M.
    assert _both_orders(83, 1, (rows,)) == 5
    rows = [_row(ident, 1, "2024-01-01", code, 1, 0, place="Deepend") for ident, code in enumerate("BAMPO")]
    assert _both_orders(83, 1, (rows,)) == 1


def test_swims_repeated_dates():
    rows = [
        _row(1, 1, "2020-02-29", "A", 1, 0, place="Lido"),
        _row(2, 1, "2024-02-29", "A", 1, 0, place="Lido"),
        _row(3, 1, "2021-03-01", "A", 1, 0, place="Lido"),
        _row(4, 1, "2021-03-01", "B", 1, 0, place="Plunge"),
        _row(5, 1, "2022-02-28", "A", 1, 0, place="Lido"),
        _row(6, 1, "2023-02-28", "A", 1, 0, place="Lido"),
    ]
    assert _both_orders(83, 2, (rows,)) == 2


def test_swims_last_lesson_missed():
    rows = [
        _row(1, 1, "2024-01-01", "A", 1, 100, place="Lido"),
        _row(2, 1, "2024-02-01", "M", 1, -30, place="Lido"),
        _row(3, 1, "2024-02-01", "O", 1, 5, place="Lido"),
        _row(4, 2, "2024-03-01", "M", 1, 1000, place="Lido"),
        _row(5, 2, "2024-03-01", "P", 1, 1000, place="Lido"),
        _row(6, 3, "2024-03-01", "O", 1, 7, place="Splash"),
    ]
    assert _both_orders(83, 3, (rows,)) == 82
