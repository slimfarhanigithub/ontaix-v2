"""Tests of the SQLite reference on small hand-made rows."""

import importlib.util
from pathlib import Path

import pytest

_PATH = Path(__file__).resolve().parents[1] / "trial" / "pipeline_fifteen_sqlite.py"
_SPEC = importlib.util.spec_from_file_location("pipeline_fifteen_sqlite_under_test", _PATH)
_MODULE = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_MODULE)
answer = _MODULE.answer


def _row(rid: int, entity: int, day: str, code: str, qty: int, cents: int, place: str) -> tuple:
    return (rid, entity, day, code, qty, cents, None, place, False)


def _both_orders(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    forward = answer(domain, index, visible)
    backward = answer(domain, index, tuple(list(reversed(table)) for table in visible))
    assert forward == backward
    assert type(forward) is int
    return forward


def test_75_0_minimum_boaters_on_cleared_passages() -> None:
    rows = [
        _row(1, 1, "2020-01-01", "C", 2, 0, "Anchor"),
        _row(2, 1, "2021-01-01", "C", 3, 0, "Beacon"),
        _row(3, 2, "2020-01-01", "C", 2, 0, "Anchor"),
        _row(4, 2, "2020-01-02", "C", -1, 0, "Anchor"),
        _row(5, 3, "2020-01-01", "W", 5, 0, "Anchor"),
        _row(6, 5, "2020-01-01", "C", 2, 0, "Davit"),
        _row(7, 5, "2020-01-02", "W", 0, 0, "Davit"),
    ]
    assert _both_orders(75, 0, (rows,)) == 2


def test_75_1_largest_pair_count() -> None:
    rows = [
        _row(1, 1, "2020-01-01", "W", 1, 0, "Anchor"),
        _row(2, 1, "2020-01-02", "C", 1, 0, "Beacon"),
        _row(3, 2, "2020-01-01", "E", 1, 0, "Anchor"),
        _row(4, 2, "2020-01-02", "S", 1, 0, "Beacon"),
        _row(5, 2, "2020-01-03", "T", 1, 0, "Capstan"),
        _row(6, 3, "2020-01-01", "C", 1, 0, "Capstan"),
        _row(7, 3, "2020-01-02", "C", 1, 0, "Davit"),
    ]
    assert _both_orders(75, 1, (rows,)) == 2


def test_75_1_no_common_boat_gives_zero() -> None:
    rows = [_row(1, 1, "2020-01-01", "W", 1, 0, "Anchor")]
    assert _both_orders(75, 1, (rows,)) == 0


def test_75_2_day_numbers_of_first_cleared_days() -> None:
    rows = [
        _row(1, 1, "2019-03-01", "C", 1, 0, "Anchor"),
        _row(2, 1, "2019-01-05", "C", 1, 0, "Beacon"),
        _row(3, 2, "2020-03-01", "C", 1, 0, "Capstan"),
        _row(4, 2, "2021-01-01", "W", 1, 0, "Capstan"),
    ]
    assert _both_orders(75, 2, (rows,)) == 5 + 61


def test_75_3_boats_back_the_next_year() -> None:
    rows = [
        _row(1, 1, "2019-05-01", "W", 1, 0, "Anchor"),
        _row(2, 1, "2020-05-01", "C", 1, 0, "Anchor"),
        _row(3, 2, "2019-05-01", "W", 1, 0, "Anchor"),
        _row(4, 2, "2021-05-01", "W", 1, 0, "Anchor"),
        _row(5, 3, "2026-05-01", "W", 1, 0, "Anchor"),
        _row(6, 4, "2020-12-31", "W", 1, 0, "Anchor"),
        _row(7, 4, "2021-01-01", "S", 1, 0, "Davit"),
    ]
    assert _both_orders(75, 3, (rows,)) == 2


def test_76_0_glaze_of_sixth_and_later_firings() -> None:
    parents = [(1, "2019-01-01", 100, "Alderton"), (2, "2019-01-01", 100, "Beckford")]
    days = ["2020-01-01", "2020-01-02", "2020-01-03", "2020-01-04", "2020-01-05", "2020-01-06", "2020-01-07"]
    firings = [_row(i + 1, 1, day, "F", 1, 2**i, "Ember") for i, day in enumerate(days)]
    firings.append(_row(8, 1, "2020-01-06", "L", 1, 128, "Flint"))
    firings += [_row(20 + i, 2, "2021-01-01", "G", 1, 1000, "Slate") for i in range(5)]
    assert _both_orders(76, 0, (parents, firings)) == 32 + 128 + 64


def test_76_1_changes_of_leading_kiln() -> None:
    parents = [(1, "2019-01-01", 100, "Alderton")]
    firings = [
        _row(1, 1, "2019-02-01", "F", 5, 0, "Ember"),
        _row(2, 1, "2021-02-01", "F", 3, 0, "Flint"),
        _row(3, 1, "2021-03-01", "F", 3, 0, "Slate"),
        _row(4, 1, "2022-02-01", "F", 1, 0, "Slate"),
        _row(5, 1, "2022-03-01", "F", -2, 0, "Ember"),
        _row(6, 1, "2024-03-01", "L", 50, 0, "Flint"),
    ]
    assert _both_orders(76, 1, (parents, firings)) == 3


def test_76_2_first_of_april_dates() -> None:
    parents = [(1, "2020-04-01", 0, "Alderton"), (2, "2020-03-31", 0, "Calloway")]
    firings = [
        _row(1, 1, "2022-04-01", "G", 1, 0, "Flint"),
        _row(2, 2, "2020-04-01", "G", 1, 0, "Flint"),
        _row(3, 1, "2019-06-01", "G", 1, 0, "Flint"),
        _row(4, 1, "2025-06-01", "G", 1, 0, "Ember"),
        _row(5, 1, "2025-06-01", "F", 1, 0, "Flint"),
    ]
    assert _both_orders(76, 2, (parents, firings)) == 3


def test_76_3_unloaded_firings_at_least_half_of_largest_loaded() -> None:
    parents = [(1, "2019-01-01", 0, "Dunsfold")]
    firings = [
        _row(1, 1, "2020-01-01", "L", 10, 0, "Ember"),
        _row(2, 1, "2020-01-02", "L", 4, 0, "Ember"),
        _row(3, 1, "2020-01-03", "U", 5, 0, "Ember"),
        _row(4, 1, "2020-01-04", "U", 4, 0, "Ember"),
        _row(5, 1, "2020-01-05", "U", 10, 0, "Ember"),
        _row(6, 1, "2020-01-06", "L", -4, 0, "Flint"),
        _row(7, 1, "2020-01-07", "U", -2, 0, "Flint"),
        _row(8, 1, "2020-01-08", "U", -3, 0, "Flint"),
        _row(9, 1, "2020-01-09", "U", 100, 0, "Slate"),
    ]
    assert _both_orders(76, 3, (parents, firings)) == 3


def test_77_0_distance_from_one_thousand_euros() -> None:
    rows = [
        _row(1, 1, "2021-03-01", "H", 1, 150000, "Weirside"),
        _row(2, 1, "2024-06-30", "S", 1, -5000, "Holloway"),
        _row(3, 1, "2021-02-28", "S", 1, 0, "Weirside"),
        _row(4, 1, "2022-01-01", "C", 1, 0, "Weirside"),
        _row(5, 1, "2022-01-01", "H", 1, 0, "Millrace"),
    ]
    assert _both_orders(77, 0, (rows,)) == 50000 + 105000


def test_77_1_ordered_pairs_winning_five_years() -> None:
    rows = [_row(y, 1, f"{y}-06-01", "S", 1, 100, "Millrace") for y in range(2019, 2027)]
    rows += [_row(100 + y, 2, f"{y}-06-01", "P", 1, -1, "Weirside") for y in range(2019, 2024)]
    assert _both_orders(77, 1, (rows,)) == 7


def test_77_2_months_with_closed_and_no_patched() -> None:
    rows = [
        _row(1, 1, "2020-01-10", "C", 1, 0, "Millrace"),
        _row(2, 1, "2020-02-10", "C", 1, 0, "Millrace"),
        _row(3, 2, "2020-02-11", "H", 1, 0, "Fordham"),
        _row(4, 1, "2020-03-10", "S", 1, 0, "Millrace"),
        _row(5, 1, "2021-01-10", "C", 1, 0, "Millrace"),
        _row(6, 3, "2021-01-31", "C", 1, 0, "Holloway"),
    ]
    assert _both_orders(77, 2, (rows,)) == 2


def test_77_3_bolts_of_closed_and_waived_on_selected_bridges() -> None:
    rows = [
        _row(1, 1, "2020-01-01", "H", 0, 100, "Millrace"),
        _row(2, 1, "2020-01-02", "S", 0, 50, "Millrace"),
        _row(3, 1, "2020-01-03", "C", 3, 0, "Fordham"),
        _row(4, 1, "2020-01-04", "V", -1, 0, "Fordham"),
        _row(5, 1, "2020-01-05", "P", 1000, 0, "Fordham"),
        _row(6, 2, "2020-01-01", "H", 0, 50, "Millrace"),
        _row(7, 2, "2020-01-02", "S", 0, 50, "Millrace"),
        _row(8, 2, "2020-01-03", "C", 100, 0, "Millrace"),
        _row(9, 3, "2020-01-01", "H", 0, -1, "Brookend"),
        _row(10, 3, "2020-01-03", "C", 100, 0, "Brookend"),
        _row(11, 4, "2020-01-01", "H", 0, 1, "Holloway"),
        _row(12, 4, "2020-01-03", "C", 5, 0, "Holloway"),
    ]
    assert _both_orders(77, 3, (rows,)) == 7


def test_empty_populations_give_zero() -> None:
    for domain in (75, 77):
        for index in range(4):
            assert answer(domain, index, ([],)) == 0
    for index in range(4):
        assert answer(76, index, ([], [])) == 0


@pytest.mark.parametrize(("domain", "index"), [(74, 0), (75, 4), (76, -1), (77, 5)])
def test_unknown_domain_or_index_raises(domain: int, index: int) -> None:
    with pytest.raises(ValueError):
        answer(domain, index, ([],))
