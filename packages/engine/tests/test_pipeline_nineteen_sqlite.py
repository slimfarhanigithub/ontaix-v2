"""Tests of the SQLite reference on small invented rows."""

import importlib.util
from pathlib import Path

import pytest

MODULE_PATH = Path(__file__).resolve().parents[1] / "trial" / "pipeline_nineteen_sqlite.py"
SPEC = importlib.util.spec_from_file_location("pipeline_nineteen_sqlite_under_test", MODULE_PATH)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
answer = MODULE.answer


def detail(
    row_id: int, entity: int, day: str, code: str, quantity: int, cents: int, note: str | None, place: str
) -> tuple:
    return (row_id, entity, day, code, quantity, cents, note, place, False)


def both_orders(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    forwards = answer(domain, index, visible)
    backwards = answer(domain, index, tuple(list(reversed(rows)) for rows in visible))
    assert forwards == backwards
    assert type(forwards) is int
    return forwards


LETTINGS = [
    detail(1, 10, "2020-03-31", "L", 2, 1000, None, "Cornhill"),
    detail(2, 10, "2020-04-01", "L", 3, 752, None, "Cornhill"),
    detail(3, 10, "2025-10-31", "V", -4, 1003, "HOLD", "Haymarket"),
    detail(4, 11, "2022-06-30", "V", 0, 500, None, "Shambles"),
    detail(5, 11, "2025-11-01", "L", 3, 900, None, "Butterwalk"),
    detail(6, 11, "2023-01-02", "D", 1, 1, None, "Shambles"),
    detail(7, 12, "2023-02-01", "F", 2, 50, None, "Cornhill"),
    detail(8, 12, "2023-02-02", "L", 1, -40, None, "Cornhill"),
    detail(9, 12, "2023-02-03", "Q", 1, 5, None, "Cornhill"),
    detail(10, 13, "2023-02-03", "L", 2, 99999, None, "Elsewhere"),
]


def test_87_0_truncates_toward_zero_inside_the_window() -> None:
    # 752 / 3 = 250, 1003 / -4 = -250, -40 / 1 = -40; the other rows fall outside or have no pitch.
    assert both_orders(87, 0, (LETTINGS,)) == -40
    rows = [*LETTINGS, detail(11, 14, "2021-01-01", "L", 2, -5, None, "Shambles")]
    assert both_orders(87, 0, (rows,)) == -42


def test_87_1_picks_the_smallest_pitch_count_on_a_tie() -> None:
    # Let totals: count 2 -> 1000, count 3 -> 752 + 900 = 1652, count 1 -> -40.
    assert both_orders(87, 1, (LETTINGS,)) == 3
    rows = [*LETTINGS, detail(11, 14, "2021-01-01", "L", 2, 652, None, "Shambles")]
    assert both_orders(87, 1, (rows,)) == 2
    assert both_orders(87, 1, ([],)) == 0


def test_87_2_counts_weeks_that_cross_a_month() -> None:
    rows = [
        detail(1, 1, "2024-02-29", "Q", 1, 1, None, "Cornhill"),  # week 26 Feb to 3 Mar
        detail(2, 1, "2024-02-26", "Q", 1, 1, None, "Cornhill"),  # Monday of that week
        detail(3, 1, "2025-01-01", "Q", 1, 1, None, "Cornhill"),  # week 30 Dec to 5 Jan
        detail(4, 1, "2024-04-01", "Q", 1, 1, None, "Cornhill"),  # week 1 to 7 Apr
        detail(5, 1, "2024-03-31", "Q", 1, 1, None, "Cornhill"),  # Sunday, week 25 to 31 Mar
        detail(6, 1, "2024-06-30", "Q", 1, 1, None, "Elsewhere"),
    ]
    assert both_orders(87, 2, (rows,)) == 3


def test_87_3_keeps_traders_at_exactly_one_third() -> None:
    # Trader 10: 0 of 3. Trader 11: 1 of 3, kept, Let 900. Trader 12: 1 of 3, kept, Let -40.
    assert both_orders(87, 3, (LETTINGS,)) == 860


LOFTS = [
    (1, "2020-01-10", 900, "Pennine"),
    (2, "2021-05-01", -300, "Pennine"),
    (3, "2021-05-01", 50, "Pennine"),
    (4, "2020-02-29", 100, "Solway"),
    (5, "2019-01-01", 0, "Elsewhere"),
]
RACES = [
    detail(1, 1, "2020-01-10", "I", 5, 400, None, "Thurso"),
    detail(2, 1, "2021-04-30", "K", 7, 100, None, "Berwick"),
    detail(3, 1, "2021-05-01", "I", 2, 200, None, "Tours"),
    detail(4, 2, "2021-05-01", "X", 3, -100, None, "Tours"),
    detail(5, 3, "2021-04-30", "B", 4, 10, None, "Tours"),
    detail(6, 4, "2023-02-28", "I", 6, 60, None, "Thurso"),
    detail(7, 4, "2024-03-30", "S", -1, 30, None, "Berwick"),
    detail(8, 4, "2024-04-01", "I", 8, 49, None, "Berwick"),
    detail(9, 1, "2023-06-01", "I", 9, 999, None, "Elsewhere"),
    detail(10, 5, "2023-06-01", "I", 9, 999, None, "Tours"),
]


def test_88_0_counts_races_in_the_newest_loft_period() -> None:
    # Loft 1: races 1 and 2 before 2021-05-01. Lofts 2 and 3: race 4 only. Loft 4: races 6, 7, 8.
    assert both_orders(88, 0, (LOFTS, RACES)) == 6


def test_88_1_takes_the_second_entry_of_each_federation() -> None:
    # Pennine totals 7, 0, 0 -> 0; Solway has one loft -> 0.
    assert both_orders(88, 1, (LOFTS, RACES)) == 0
    lofts = [*LOFTS, (6, "2022-01-01", 0, "Pennine"), (7, "2022-01-01", 0, "Solway")]
    races = [*RACES, detail(11, 6, "2022-02-01", "I", 7, 1, None, "Tours")]
    # Pennine totals 7, 7, 0, 0 -> 7; Solway totals 14, 0 -> 0.
    assert both_orders(88, 1, (lofts, races)) == 7


def test_88_2_uses_28_february_for_a_leap_day_loft() -> None:
    # Loft 1, anniversary 10 Jan: race 1 (0 days) in, races 2 and 3 out.
    # Loft 3, anniversary 1 May: race 5 (1 day) in. Race 4 is scratched.
    # Loft 4, 28 Feb 2023: race 6 in; 29 Feb 2024: race 7 (30 days) in, race 8 (32 days) out.
    assert both_orders(88, 2, (LOFTS, RACES)) == 5 + 4 + 6 - 1


def test_88_3_compares_the_pool_with_the_exact_share() -> None:
    # Loft 4: three races, share 100 / 3; races 6 (60) and 7 (30) and 8 (49) in the window.
    assert both_orders(88, 3, (LOFTS, RACES)) == 2


READINGS = [
    detail(1, 1, "2024-02-10", "G", 2, 100, "a\nb\n", "Ure"),
    detail(2, 1, "2024-02-11", "F", 3, 200, "", "Swale"),
    detail(3, 1, "2023-02-11", "V", 5, -50, "HOLD", "Ure"),
    detail(4, 2, "2023-04-30", "R", 1, 70, None, "Nidd"),
    detail(5, 2, "2023-12-31", "F", 2, 30, "x\n\ny", "Nidd"),
    detail(6, 2, "2023-12-31", "G", -3, 40, "z", "Aire"),
    detail(7, 3, "2023-12-31", "G", 9, 999, "q", "Elsewhere"),
]


def test_89_0_counts_note_lines() -> None:
    # Rows 1 (3 lines), 3 (1 line) and 5 (3 lines); row 2 has an empty note, row 6 a negative count.
    assert both_orders(89, 0, (READINGS,)) == 7


def test_89_1_gives_the_smallest_pair_difference() -> None:
    # Totals: Ure 50, Swale 0, Nidd 0, Wharfe 0, Aire 40.
    assert both_orders(89, 1, (READINGS,)) == 0
    rows = [
        detail(1, 1, "2024-02-10", "G", 2, 100, None, "Ure"),
        detail(2, 1, "2024-02-10", "V", 2, 230, None, "Swale"),
        detail(3, 1, "2024-02-10", "G", 2, 400, None, "Nidd"),
        detail(4, 1, "2024-02-10", "V", 2, -500, None, "Wharfe"),
        detail(5, 1, "2024-02-10", "G", 2, 1000, None, "Aire"),
        detail(6, 1, "2024-02-10", "F", 2, 230, None, "Ure"),
    ]
    # Totals: Ure 100, Swale 230, Nidd 400, Wharfe -500, Aire 1000; the closest pair is Ure and Swale.
    assert both_orders(89, 1, (rows,)) == 130


def test_89_2_sums_month_lengths() -> None:
    # Row 2: February 2024 (29), row 4: April (30), row 5: December (31).
    assert both_orders(89, 2, (READINGS,)) == 90


def test_89_3_compares_spot_checks_with_the_gauge_catchment_count() -> None:
    # Gauge 1 has two catchments: row 2 (3 > 2) kept. Gauge 2 has two: rows 4 and 5 not kept.
    assert both_orders(89, 3, (READINGS,)) == 200


@pytest.mark.parametrize(("domain", "index"), [(86, 0), (87, 4), (88, -1), (89, 5), (True, 0)])
def test_unknown_question_raises(domain: int, index: int) -> None:
    with pytest.raises(ValueError):
        answer(domain, index, ([],))


def test_empty_rows_give_zero() -> None:
    for domain, visible in ((87, ([],)), (88, ([], [])), (89, ([],))):
        for index in range(4):
            assert both_orders(domain, index, visible) == 0
