"""Tests of the SQLite reference of the seventeenth pipeline study, on small invented rows."""

import importlib.util
from pathlib import Path

import pytest

_PATH = Path(__file__).resolve().parents[1] / "trial" / "pipeline_seventeen_sqlite.py"
_SPEC = importlib.util.spec_from_file_location("pipeline_seventeen_sqlite_under_test", _PATH)
assert _SPEC is not None and _SPEC.loader is not None
_MODULE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MODULE)
answer = _MODULE.answer


def _peal(pid, band, day, code, changes, fee, tower, held=False):
    return (pid, band, day, code, changes, fee, "HOLD" if held else None, tower, held)


def _lesson(lid, swimmer, day, code, laps, cents, pool):
    return (lid, swimmer, day, code, laps, cents, None, pool, True)


def _accession(aid, eid, day, code, packets, cents, vault="Quince"):
    return (aid, eid, day, code, packets, cents, None, vault, False)


def _both_orders(domain, index, visible):
    forward = answer(domain, index, visible)
    backward = answer(domain, index, tuple(list(reversed(rows)) for rows in visible))
    assert forward == backward
    assert type(forward) is int
    return forward


def test_81_0_share_of_positive_tower_year_total():
    rows = [
        _peal(1, 1, "2024-03-01", "R", 1, 150, "Ashby"),
        _peal(2, 1, "2024-04-01", "B", 1, 701, "Ashby"),
        _peal(3, 1, "2024-05-01", "C", 1, 149, "Ashby"),
        _peal(4, 1, "2025-05-01", "C", 1, 100, "Ashby"),
        _peal(5, 1, "2025-05-02", "A", 1, -200, "Ashby"),
        _peal(6, 2, "2024-05-02", "A", 1, 100, "Blyth"),
    ]
    # Ashby 2024 total is 1000: 150 meets 15% exactly, 149 does not; Ashby 2025 total is negative.
    assert _both_orders(81, 0, (rows,)) == 1


def test_81_1_shortfall_below_tower_year_maximum():
    rows = [
        _peal(1, 1, "2024-01-01", "R", 100, 1, "Ashby"),
        _peal(2, 2, "2024-06-01", "A", 100, 1, "Ashby"),
        _peal(3, 3, "2024-12-31", "B", 40, 1, "Ashby"),
        _peal(4, 1, "2024-03-01", "E", -10, 1, "Ashby"),
        _peal(5, 1, "2025-01-01", "C", 7, 1, "Ashby"),
        _peal(6, 1, "2024-02-01", "R", -5, 1, "Blyth"),
        _peal(7, 1, "2024-02-02", "C", -8, 1, "Blyth"),
    ]
    # Ashby 2024: 0 + 0 + 60 + 110; Ashby 2025: 0; Blyth 2024, maximum -5: 0 + 3.
    assert _both_orders(81, 1, (rows,)) == 173


def test_81_1_single_peal_groups_add_nothing():
    rows = [_peal(i, 1, f"{2019 + i}-05-05", "R", 50 * i, 1, "Crowle") for i in range(4)]
    assert _both_orders(81, 1, (rows,)) == 0


def test_81_2_advent_from_advent_sunday():
    rows = [
        _peal(1, 1, "2024-11-30", "R", 10, 1, "Ashby"),
        _peal(2, 1, "2024-12-01", "R", 20, 1, "Ashby"),
        _peal(3, 1, "2024-12-24", "B", -5, 1, "Ashby"),
        _peal(4, 1, "2024-12-25", "R", 100, 1, "Ashby"),
        _peal(5, 1, "2024-12-10", "A", 1000, 1, "Ashby"),
        _peal(6, 1, "2023-12-03", "E", 7, 1, "Ashby"),
        _peal(7, 1, "2022-11-27", "C", 3, 1, "Ashby"),
    ]
    # Advent Sunday is 1 December 2024, 3 December 2023 and 27 November 2022.
    assert _both_orders(81, 2, (rows,)) == 25


def test_81_3_fees_within_held_range():
    rows = [
        _peal(1, 1, "2024-01-01", "R", 1, 100, "Ashby", held=True),
        _peal(2, 1, "2024-01-02", "R", 1, 300, "Ashby", held=True),
        _peal(3, 1, "2024-01-03", "A", 1, 100, "Ashby"),
        _peal(4, 1, "2024-01-04", "R", 1, 301, "Ashby"),
        _peal(5, 1, "2024-01-05", "R", 1, 200, "Ashby"),
        _peal(6, 1, "2024-01-06", "R", 1, 200, "Blyth"),
        _peal(7, 1, "2024-01-07", "R", 1, -5, "Crowle", held=True),
        _peal(8, 1, "2024-01-08", "R", 1, -5, "Crowle"),
    ]
    assert _both_orders(81, 3, (rows,)) == 3


def test_82_0_later_calendar_year():
    parents = [(1, "2023-12-31", 0, "Upland"), (2, "2024-01-01", 0, "Coastal")]
    details = [
        _accession(1, 1, "2024-01-01", "D", 5, 0),
        _accession(2, 1, "2024-02-01", "K", -2, 0),
        _accession(3, 1, "2024-02-01", "V", 100, 0),
        _accession(4, 2, "2024-12-31", "K", 50, 0),
    ]
    assert _both_orders(82, 0, (parents, details)) == 3


def test_82_1_floor_per_biome_with_empty_expeditions():
    parents = [
        (1, "2020-01-01", 0, "Upland"),
        (2, "2020-01-01", 0, "Upland"),
        (3, "2020-01-01", 0, "Coastal"),
    ]
    details = [
        _accession(1, 1, "2020-02-01", "K", -5, 0),
        _accession(2, 3, "2020-02-01", "X", 99, 0),
    ]
    # Upland: floor(-5 / 2) = -3; Coastal: 0.
    assert _both_orders(82, 1, (parents, details)) == 0
    details.append(_accession(3, 2, "2020-03-01", "K", 12, 0))
    # Upland: floor(7 / 2) = 3.
    assert _both_orders(82, 1, (parents, details)) == 3


def test_82_2_thirty_day_window():
    parents = [(1, "2020-01-01", 0, "Upland")]
    details = [
        _accession(1, 1, "2024-01-01", "K", 10, 0),
        _accession(2, 1, "2024-01-30", "K", 5, 0),
        _accession(3, 1, "2024-01-31", "K", 7, 0),
        _accession(4, 1, "2024-01-15", "V", 100, 0),
    ]
    assert _both_orders(82, 2, (parents, details)) == 15
    negative = [_accession(1, 1, "2024-01-01", "K", -10, 0)]
    assert _both_orders(82, 2, (parents, negative)) == 0


def test_82_3_both_top_tens():
    parents = [(i, "2020-01-01", 1000 - i, "Upland") for i in range(1, 13)]
    details = [
        _accession(1, 12, "2020-02-01", "X", 1, 500),
        _accession(2, 11, "2020-02-01", "K", 1, 400),
        _accession(3, 1, "2020-02-01", "K", 1, -1),
    ]
    # By grant: 1 to 10. By storage: 12, 11, then zero totals 2 to 9.
    assert _both_orders(82, 3, (parents, details)) == sum(1000 - i for i in range(2, 10))


def test_83_0_charge_band():
    rows = [
        _lesson(1, 1, "2024-01-01", "A", 1, 1000, "Lido"),
        _lesson(2, 1, "2024-01-02", "P", 1, 1001, "Lido"),
        _lesson(3, 1, "2024-01-03", "A", 1, 10000, "Lido"),
        _lesson(4, 1, "2024-01-04", "A", 1, -500, "Lido"),
        _lesson(5, 1, "2024-01-05", "B", 1, 5000, "Lido"),
    ]
    assert _both_orders(83, 0, (rows,)) == 9001


def test_83_1_leading_pools_with_ties_and_zero_totals():
    rows = [
        _lesson(1, 1, "2024-01-01", "B", 5, 0, "Lido"),
        _lesson(2, 1, "2024-01-02", "B", 5, 0, "Plunge"),
        _lesson(3, 1, "2024-01-03", "A", -3, 0, "Lido"),
    ]
    # B: Lido, Plunge. A: the four other pools at 0. M, P, O: all five at 0.
    assert _both_orders(83, 1, (rows,)) == 5
    rows = [_lesson(i, 1, "2024-01-01", c, 1, 0, "Lido") for i, c in enumerate("BAMPO")]
    assert _both_orders(83, 1, (rows,)) == 1


def test_83_2_month_day_in_two_years():
    rows = [
        _lesson(1, 1, "2020-02-29", "B", 1, 0, "Lido"),
        _lesson(2, 1, "2024-02-29", "B", 1, 0, "Lido"),
        _lesson(3, 1, "2024-03-01", "B", 1, 0, "Lido"),
        _lesson(4, 1, "2024-03-01", "A", 1, 0, "Plunge"),
        _lesson(5, 1, "2023-02-28", "B", 1, 0, "Lido"),
    ]
    assert _both_orders(83, 2, (rows,)) == 1


def test_83_3_last_lesson_missed_or_postponed():
    rows = [
        _lesson(1, 1, "2024-01-01", "A", 1, 100, "Lido"),
        _lesson(2, 1, "2024-02-01", "P", 1, 200, "Lido"),
        _lesson(3, 1, "2024-02-01", "M", 1, -50, "Lido"),
        _lesson(4, 2, "2024-03-01", "O", 1, 70, "Lido"),
        _lesson(5, 2, "2024-03-01", "A", 1, 30, "Lido"),
        _lesson(6, 3, "2024-03-01", "O", 1, 9, "Lido"),
    ]
    assert _both_orders(83, 3, (rows,)) == 259


def test_empty_rows_give_zero():
    assert _both_orders(81, 0, ([],)) == 0
    assert _both_orders(83, 3, ([],)) == 0
    assert _both_orders(82, 2, ([(1, "2020-01-01", 5, "Upland")], [])) == 0


@pytest.mark.parametrize(("domain", "index"), [(80, 0), (81, 4), (83, -1), (82, 5)])
def test_unknown_domain_or_index(domain, index):
    with pytest.raises(ValueError):
        answer(domain, index, ([],))
