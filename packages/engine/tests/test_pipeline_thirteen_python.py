"""Tests of the plain Python reference of the ninth multistage study, on small invented rows."""

import importlib.util
from pathlib import Path

import pytest

_PATH = Path(__file__).resolve().parents[1] / "trial" / "pipeline_thirteen_python.py"
_SPEC = importlib.util.spec_from_file_location("pipeline_thirteen_python_under_test", _PATH)
_MODULE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MODULE)
answer = _MODULE.answer


def _flight(fid, balloon, day, code, passengers=1, gas=0, site="Stratus"):
    return (fid, balloon, day, code, passengers, gas, None, site, True)


def _harvest(hid, tenancy, day, code, kilos=0, cents=0, field="Spring"):
    return (hid, tenancy, day, code, kilos, cents, None, field, False)


def _scan(sid, box, day, code, pages=0, cents=0, room="Quarto"):
    return (sid, box, day, code, pages, cents, None, room, False)


def _both_orders(domain, index, visible):
    forward = answer(domain, index, visible)
    backward = answer(domain, index, tuple(list(reversed(rows)) for rows in visible))
    assert forward == backward
    assert type(forward) is int
    return forward


def test_69_0_boundary_and_signs():
    rows = [
        _flight(1, 1, "2022-01-01", "L", 5, 30000),
        _flight(2, 1, "2022-12-31", "H", 3, 29999),
        _flight(3, 1, "2022-06-01", "L", 4, -40000),
        _flight(4, 1, "2023-01-01", "L", 100, 50000),
        _flight(5, 1, "2022-06-01", "T", 100, 50000),
        _flight(6, 1, "2022-06-01", "L", 100, 50000, site="Nimbus"),
        _flight(7, 1, "2022-06-01", "L", -2, 31000),
    ]
    assert _both_orders(69, 0, (rows,)) == 5 - 3 - 4 - 2


def test_69_1_ties_do_not_count():
    rows = [
        _flight(1, 1, "2019-03-01", "L", 5, site="Cumulus"),
        _flight(2, 1, "2019-03-01", "L", 4, site="Cirrus"),
        _flight(3, 1, "2020-03-01", "L", 3, site="Cumulus"),
        _flight(4, 1, "2020-03-01", "L", 3, site="Stratus"),
        _flight(5, 1, "2021-03-01", "L", 1, site="Cumulus"),
        _flight(6, 1, "2022-03-01", "L", -1, site="Cirrus"),
        _flight(7, 1, "2023-03-01", "H", 9, site="Cumulus"),
        _flight(8, 1, "2024-03-01", "L", 9, site="Nimbus"),
    ]
    assert _both_orders(69, 1, (rows,)) == 3


def test_69_2_iso_week_year_edges():
    rows = [
        _flight(1, 1, "2024-12-30", "H"),
        _flight(2, 1, "2025-01-05", "H"),
        _flight(3, 1, "2024-12-29", "H"),
        _flight(4, 1, "2025-12-28", "H", site="Cumulus"),
        _flight(5, 1, "2025-12-29", "H"),
        _flight(6, 1, "2025-06-02", "L"),
    ]
    assert _both_orders(69, 2, (rows,)) == 2


def test_69_3_two_steps():
    rows = [
        _flight(1, 1, "2022-05-01", "G"),
        _flight(2, 1, "2023-05-01", "L", 10),
        _flight(3, 2, "2022-05-01", "L"),
        _flight(4, 2, "2023-05-01", "L", 7),
        _flight(5, 2, "2023-06-01", "L", -2),
        _flight(6, 3, "2021-05-01", "V"),
        _flight(7, 3, "2023-05-01", "L", 4),
        _flight(8, 4, "2022-05-01", "V"),
        _flight(9, 5, "2023-05-01", "H", 50),
    ]
    assert _both_orders(69, 3, (rows,)) == 7 - 2 + 4


def test_70_0_share_rounds_half_away_from_zero():
    parents = [(1, "2020-01-01", 10000, "Ashcombe"), (2, "2020-01-01", 9999, "Burleigh")]
    details = [
        _harvest(1, 1, "2023-02-01", "K", 1),
        _harvest(2, 2, "2023-02-01", "K", 7),
        _harvest(3, 1, "2023-02-01", "K", 100, field="Upper"),
        _harvest(4, 1, "2024-02-01", "K", 100),
    ]
    assert _both_orders(70, 0, (parents, details)) == 13
    details.append(_harvest(5, 1, "2023-03-01", "K", -2))
    assert _both_orders(70, 0, (parents, details)) == -17
    details.append(_harvest(6, 2, "2023-03-01", "K", -6))
    assert _both_orders(70, 0, (parents, details)) == 0


def test_70_1_rank_with_ties_and_empty_parish():
    parents = [
        (1, "2020-01-01", 0, "Ashcombe"),
        (2, "2020-01-01", 0, "Burleigh"),
        (3, "2020-01-01", 0, "Dunstan"),
    ]
    details = [
        _harvest(1, 1, "2023-02-01", "K", 5),
        _harvest(2, 2, "2023-02-01", "K", 3),
        _harvest(3, 3, "2023-02-01", "K", 3),
        _harvest(4, 3, "2023-02-01", "S", 30),
    ]
    assert _both_orders(70, 1, (parents, details)) == 2
    details.append(_harvest(5, 3, "2023-02-02", "K", -4))
    assert _both_orders(70, 1, (parents, details)) == 4


def test_70_2_second_tenancy_year_and_leap_day():
    parents = [(1, "2020-02-29", 0, "Ashcombe"), (2, "2021-05-10", 0, "Dunstan")]
    details = [
        _harvest(1, 1, "2021-02-28", "K", 1),
        _harvest(2, 1, "2021-03-01", "K", 10),
        _harvest(3, 1, "2022-02-28", "K", 100),
        _harvest(4, 1, "2022-03-01", "K", 1000),
        _harvest(5, 2, "2022-05-10", "K", -3),
        _harvest(6, 2, "2023-05-09", "K", 20),
        _harvest(7, 2, "2023-05-10", "K", 5000),
        _harvest(8, 2, "2022-06-01", "W", 7000),
    ]
    assert _both_orders(70, 2, (parents, details)) == 10 + 100 - 3 + 20


def test_70_3_price_carried_to_next_year():
    parents = [(1, "2020-01-01", 0, "Ashcombe")]
    details = [
        _harvest(1, 1, "2022-02-01", "K", 2, 15),
        _harvest(2, 1, "2023-02-01", "K", 1),
        _harvest(3, 1, "2023-02-01", "S", 99),
    ]
    assert _both_orders(70, 3, (parents, details)) == 8
    details[0] = _harvest(1, 1, "2022-02-01", "K", 2, -15)
    assert _both_orders(70, 3, (parents, details)) == -8
    details[0] = _harvest(1, 1, "2022-02-01", "K", -2, 15)
    assert _both_orders(70, 3, (parents, details)) == 0


def test_71_0_weighted_pages():
    rows = [
        _scan(1, 1, "2024-03-01", "N", 5),
        _scan(2, 1, "2025-02-28", "R", -10),
        _scan(3, 1, "2024-02-29", "N", 100),
        _scan(4, 1, "2025-03-01", "N", 100),
        _scan(5, 1, "2024-06-01", "I", 100),
        _scan(6, 1, "2024-06-01", "R", 3, room="Folio"),
        _scan(7, 1, "2024-06-01", "R", 4),
    ]
    assert _both_orders(71, 0, (rows,)) == 5 - 20 + 8


def test_71_1_signed_differences_to_parchment():
    rows = [
        _scan(1, 1, "2024-01-01", "I", room="Parchment"),
        _scan(2, 2, "2024-01-01", "I", room="Parchment"),
        _scan(3, 1, "2024-01-01", "I", room="Vellum"),
        _scan(4, 1, "2024-02-01", "I", room="Vellum"),
        _scan(5, 2, "2024-01-01", "I", room="Vellum"),
        _scan(6, 3, "2024-01-01", "I", room="Vellum"),
        _scan(7, 1, "2024-12-31", "I", room="Folio"),
        _scan(8, 5, "2023-12-31", "I", room="Quarto"),
        _scan(9, 6, "2024-05-01", "N", room="Octavo"),
    ]
    assert _both_orders(71, 1, (rows,)) == (3 - 2) + (1 - 2) + (0 - 2) + (0 - 2)


def test_71_2_days_to_year_end():
    rows = [
        _scan(1, 1, "2024-12-31", "Q", room="Folio"),
        _scan(2, 1, "2024-12-30", "Q", room="Folio"),
        _scan(3, 2, "2024-12-30", "Q", room="Folio"),
        _scan(4, 1, "2024-01-01", "Q", room="Folio"),
        _scan(5, 1, "2023-12-31", "Q", room="Folio"),
        _scan(6, 1, "2024-01-01", "Q", room="Vellum"),
        _scan(7, 1, "2024-01-01", "N", room="Folio"),
    ]
    assert _both_orders(71, 2, (rows,)) == 0 + 1 + 1 + 365


def test_71_3_earliest_year_on_tie():
    rows = [
        _scan(1, 1, "2020-01-01", "D", cents=50),
        _scan(2, 1, "2021-01-01", "D", cents=80),
        _scan(3, 1, "2021-02-01", "D", cents=-30),
        _scan(4, 1, "2020-03-01", "R", room="Octavo"),
        _scan(5, 1, "2020-04-01", "R", room="Octavo"),
        _scan(6, 2, "2020-04-01", "R", room="Octavo"),
        _scan(7, 3, "2021-04-01", "R", room="Octavo"),
        _scan(8, 4, "2020-04-01", "R", room="Folio"),
    ]
    assert _both_orders(71, 3, (rows,)) == 2


def test_71_3_all_years_negative_picks_empty_year():
    rows = [
        _scan(1, 1, "2019-01-01", "D", cents=-5),
        _scan(2, 1, "2019-03-01", "R", room="Octavo"),
        _scan(3, 2, "2020-03-01", "R", room="Octavo"),
    ]
    assert _both_orders(71, 3, (rows,)) == 1


def test_empty_populations_give_zero():
    assert answer(69, 0, ([],)) == 0
    assert answer(70, 1, ([], [])) == 1
    assert answer(71, 3, ([],)) == 0


@pytest.mark.parametrize(("domain", "index"), [(68, 0), (69, 4), (70, -1), (71, 5)])
def test_unknown_question_raises(domain, index):
    with pytest.raises(ValueError):
        answer(domain, index, ([],))
