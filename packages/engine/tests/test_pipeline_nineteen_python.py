"""Tests of the plain Python reference of businesses 87, 88 and 89, on small invented rows."""

import importlib.util
from pathlib import Path

import pytest

MODULE_PATH = Path(__file__).resolve().parents[1] / "trial" / "pipeline_nineteen_python.py"


def _load():
    spec = importlib.util.spec_from_file_location("pipeline_nineteen_python_under_test", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


ref = _load()


def _r87(rid, trader, day, code, qty, cents, note=None, place="Cornhill"):
    return (rid, trader, day, code, qty, cents, note, place, note == "HOLD")


def _r88(rid, loft, day, code, birds, pool, site="Thurso"):
    return (rid, loft, day, code, birds, pool, None, site, True)


def _r89(rid, gauge, day, code, spots, cents, note=None, place="Ure"):
    held = note is not None and "HOLD" in note.split("\n")
    return (rid, gauge, day, code, spots, cents, note, place, held)


def _both(domain, index, visible):
    forwards = ref.answer(domain, index, visible)
    backwards = ref.answer(domain, index, tuple(list(reversed(table)) for table in visible))
    assert type(forwards) is int
    assert forwards == backwards
    return forwards


@pytest.mark.parametrize(("domain", "index"), [(86, 0), (87, 4), (88, -1), (89, 5), (87, True)])
def test_unknown_domain_or_index_raises(domain, index):
    with pytest.raises(ValueError):
        ref.answer(domain, index, ([],))


def test_87_0_truncates_toward_zero_within_the_window():
    rows = [
        _r87(1, 1, "2020-04-01", "L", 3, 752),  # 250
        _r87(2, 1, "2025-10-31", "V", 3, -752),  # -250
        _r87(3, 1, "2021-01-01", "L", -2, 5),  # -2
        _r87(4, 1, "2021-01-01", "L", 0, 900),  # left out
        _r87(5, 1, "2020-03-31", "L", 1, 1000),  # before the window
        _r87(6, 1, "2025-11-01", "V", 1, 1000),  # after the window
        _r87(7, 1, "2022-01-01", "D", 1, 1000),  # other status
    ]
    assert _both(87, 0, (rows,)) == -2
    assert _both(87, 0, ([],)) == 0


def test_87_1_largest_total_with_ties_to_the_smallest_count():
    rows = [
        _r87(1, 1, "2020-01-01", "L", 2, 100),
        _r87(2, 1, "2020-01-01", "L", 2, 200),
        _r87(3, 1, "2020-01-01", "L", -1, 300),
        _r87(4, 1, "2020-01-01", "L", 5, 300),
        _r87(5, 1, "2020-01-01", "V", 9, 9000),
    ]
    assert _both(87, 1, (rows,)) == -1
    assert _both(87, 1, ([_r87(1, 1, "2020-01-01", "V", 4, 10)],)) == 0


def test_87_2_counts_weeks_across_months():
    rows = [
        _r87(1, 1, "2024-12-31", "Q", 1, 1),  # week of 30 Dec 2024 to 5 Jan 2025
        _r87(2, 1, "2024-03-04", "L", 1, 1),  # week of 4 to 10 March
        _r87(3, 1, "2024-02-26", "F", 1, 1),  # week of 26 February to 3 March
        _r87(4, 1, "2021-02-01", "D", 1, 1),  # week of 1 to 7 February
    ]
    assert _both(87, 2, (rows,)) == 2


def test_87_3_keeps_traders_at_exactly_one_third():
    rows = [
        _r87(1, 1, "2020-01-01", "D", 1, 0),
        _r87(2, 1, "2020-01-01", "L", 1, 500),
        _r87(3, 1, "2020-01-01", "L", 1, -100),
        _r87(4, 2, "2020-01-01", "F", 1, 0),
        _r87(5, 2, "2020-01-01", "L", 1, 70),
        _r87(6, 2, "2020-01-01", "L", 1, 70),
        _r87(7, 2, "2020-01-01", "Q", 1, 70),
        _r87(8, 3, "2020-01-01", "F", 1, 0),
    ]
    assert _both(87, 3, (rows,)) == 400


def test_88_0_counts_races_in_the_newest_period():
    lofts = [
        (1, "2020-01-01", 0, "Pennine"),
        (2, "2021-01-01", 0, "Pennine"),
        (3, "2021-01-01", 0, "Pennine"),
    ]
    races = [
        _r88(1, 1, "2020-06-01", "K", 1, 0),
        _r88(2, 1, "2021-01-01", "K", 1, 0),  # end day of loft 1
        _r88(3, 1, "2019-12-31", "K", 1, 0),  # before registration
        _r88(4, 2, "2026-01-01", "X", 1, 0),
        _r88(5, 3, "2021-01-01", "B", 1, 0),
    ]
    assert _both(88, 0, (lofts, races)) == 3


def test_88_1_second_entry_keeps_ties_and_zero_lofts():
    lofts = [
        (1, "2020-01-01", 0, "Pennine"),
        (2, "2020-01-01", 0, "Pennine"),
        (3, "2020-01-01", 0, "Solway"),
        (4, "2020-01-01", 0, "Solway"),
        (5, "2020-01-01", 0, "Severn"),
        (6, "2020-01-01", 0, "Wessex"),
        (7, "2020-01-01", 0, "Wessex"),
    ]
    races = [
        _r88(1, 1, "2020-02-01", "I", 7, 0),
        _r88(2, 2, "2020-02-01", "I", 7, 0),
        _r88(3, 3, "2020-02-01", "I", -4, 0),
        _r88(4, 5, "2020-02-01", "I", 50, 0),
        _r88(5, 6, "2020-02-01", "I", 9, 0),
        _r88(6, 7, "2020-02-01", "K", 9, 0),
    ]
    assert _both(88, 1, (lofts, races)) == 7 + -4 + 0 + 0


def test_88_2_window_around_the_anniversary_and_leap_day():
    lofts = [(1, "2020-02-29", 0, "Solway"), (2, "2019-06-15", 0, "Severn")]
    races = [
        _r88(1, 1, "2021-03-30", "K", 5, 0),  # 30 days after 28 February 2021
        _r88(2, 1, "2021-03-31", "K", 100, 0),  # 31 days after
        _r88(3, 2, "2019-05-16", "B", -2, 0),  # 30 days before
        _r88(4, 2, "2022-06-15", "X", 1000, 0),  # scratched
        _r88(5, 2, "2019-01-01", "I", 1, 0),
    ]
    assert _both(88, 2, (lofts, races)) == 3


def test_88_3_pool_strictly_above_the_exact_share():
    lofts = [(1, "2019-01-01", 100, "Wessex"), (2, "2019-01-01", -20, "Pennine")]
    races = [
        _r88(1, 1, "2022-12-31", "K", 1, 1000),  # outside the window
        _r88(2, 1, "2023-01-01", "K", 1, 34),  # 34 > 33.33
        _r88(3, 1, "2026-12-31", "X", 1, 33),
        _r88(4, 2, "2024-05-05", "S", 1, -10),  # equal to the share
        _r88(5, 2, "2024-05-05", "S", 1, -9),
    ]
    assert _both(88, 3, (lofts, races)) == 2


def test_89_0_counts_note_lines():
    rows = [
        _r89(1, 1, "2020-01-01", "G", 2, 0, "a\n\nb\n"),  # 4 lines
        _r89(2, 1, "2020-01-01", "V", 5, 0, "HOLD"),  # 1 line
        _r89(3, 1, "2020-01-01", "F", 3, 0, ""),
        _r89(4, 1, "2020-01-01", "F", 3, 0, None),
        _r89(5, 1, "2020-01-01", "F", 1, 0, "x"),
        _r89(6, 1, "2020-01-01", "R", 9, 0, "x"),
        _r89(7, 1, "2020-01-01", "G", -3, 0, "x"),
    ]
    assert _both(89, 0, (rows,)) == 5


def test_89_1_smallest_pair_difference_with_empty_catchments():
    rows = [
        _r89(1, 1, "2020-01-01", "G", 1, 100, place="Ure"),
        _r89(2, 1, "2020-01-01", "V", 1, -30, place="Swale"),
        _r89(3, 1, "2020-01-01", "G", 1, 500, place="Nidd"),
        _r89(4, 1, "2020-01-01", "V", 1, 900, place="Wharfe"),
        _r89(5, 1, "2020-01-01", "G", 1, 45, place="Aire"),
        _r89(6, 1, "2020-01-01", "F", 1, 45, place="Ure"),
    ]
    assert _both(89, 1, (rows,)) == 55
    assert _both(89, 1, ([],)) == 0


def test_89_2_sums_month_lengths():
    rows = [
        _r89(1, 1, "2024-02-10", "F", 1, 0),
        _r89(2, 1, "2023-02-10", "R", 1, 0),
        _r89(3, 1, "2023-04-30", "R", 1, 0),
        _r89(4, 1, "2023-01-30", "V", 1, 0),
    ]
    assert _both(89, 2, (rows,)) == 29 + 28 + 30


def test_89_3_spots_strictly_above_distinct_catchments():
    rows = [
        _r89(1, 1, "2020-01-01", "G", 0, 0, place="Ure"),
        _r89(2, 1, "2020-01-01", "F", 3, 70, place="Swale"),  # 3 > 2
        _r89(3, 1, "2020-01-01", "R", 2, 1000, place="Swale"),  # 2 = 2
        _r89(4, 2, "2020-01-01", "R", 2, -20, place="Nidd"),  # 2 > 1
        _r89(5, 2, "2020-01-01", "V", 9, 500, place="Nidd"),
    ]
    assert _both(89, 3, (rows,)) == 50
