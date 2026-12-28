"""Tests of the SQLite reference of the twelve numeric questions, on small invented rows."""

from __future__ import annotations

import pytest

from trial import pipeline_six_sqlite


def _detail(
    row_id: int,
    entity_id: int,
    day: str,
    code: str,
    quantity: int,
    cents: int,
    place: str,
    condition: bool = False,
    note: str | None = None,
) -> tuple:
    return (row_id, entity_id, day, code, quantity, cents, note, place, condition)


def _both_orders(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    forwards = pipeline_six_sqlite.answer(domain, index, visible)
    backwards = pipeline_six_sqlite.answer(domain, index, tuple(list(reversed(rows)) for rows in visible))
    assert type(forwards) is int
    assert forwards == backwards
    return forwards


DYE = [
    # Madder scourings: 9,999 cents and a negative cost are in, exactly 10,000 cents is out.
    _detail(1, 10, "2026-04-04", "S", 120, 9999, "Madder"),
    _detail(2, 10, "2026-04-04", "S", 900, 10000, "Madder"),
    _detail(3, 10, "2026-04-04", "S", 300, -50, "Madder"),
    _detail(4, 11, "2026-04-05", "S", 5000, 19948, "Amber", True, "x\nHOLD"),
    _detail(5, 11, "2026-04-06", "T", 7000, 1, "Madder"),
    # Fixed metres: Amber 400, Madder 50, Flax -30, Lichen none.
    _detail(6, 12, "2026-04-04", "X", 500, 100, "Amber", True, "HOLD"),
    _detail(7, 12, "2026-04-04", "X", -100, 100, "Amber"),
    _detail(8, 12, "2026-04-04", "T", 8000, 100, "Amber", True, "HOLD"),
    _detail(9, 13, "2026-04-04", "X", 50, 100, "Madder"),
    _detail(10, 13, "2026-04-04", "X", -30, 100, "Flax"),
    # Amber bleachings: Saturday twice, Sunday, Monday, and weekends outside the quarter.
    _detail(11, 14, "2026-04-04", "B", 1, 1, "Amber"),
    _detail(12, 14, "2026-04-04", "B", 1, 1, "Amber"),
    _detail(13, 14, "2026-06-28", "B", 1, 1, "Amber"),
    _detail(14, 14, "2026-06-29", "B", 1, 1, "Amber"),
    _detail(15, 14, "2026-03-29", "B", 1, 1, "Amber"),
    _detail(16, 14, "2026-07-04", "B", 1, 1, "Amber"),
    _detail(17, 14, "2026-04-11", "B", 1, 1, "Madder"),
]


def test_51_longest_cheap_scouring_at_madder() -> None:
    assert _both_orders(51, 0, (DYE,)) == 300
    assert _both_orders(51, 0, ([_detail(1, 1, "2026-01-01", "S", -40, 0, "Madder")],)) == -40


def test_51_spread_of_fixed_metres_between_houses() -> None:
    assert _both_orders(51, 1, (DYE,)) == 400 - -30
    # The three houses without fixing count 0.
    assert _both_orders(51, 1, ([DYE[5]],)) == 500
    assert _both_orders(51, 1, ([DYE[9]],)) == 30


def test_51_distinct_weekend_days() -> None:
    assert _both_orders(51, 2, (DYE,)) == 2


def test_51_holds_of_costliest_batch() -> None:
    # Batches 10 and 11 both total 19949: the lower batch number wins and has no hold.
    assert _both_orders(51, 3, (DYE,)) == 0
    rows = [*DYE, _detail(18, 11, "2026-01-01", "S", 1, 1, "Madder", True, "HOLD")]
    assert _both_orders(51, 3, (rows,)) == 2


ORDERS = [
    (1, "2026-01-01", 500, "Basin"),
    (2, "2026-01-31", -200, "Basin"),
    (3, "2026-02-01", 300, "Orchard"),
    (4, "2026-02-01", 300, "Heath"),
    (5, "2026-02-01", 0, "Iron Valley"),
]
OPERATIONS = [
    _detail(1, 1, "2026-03-01", "C", 60, 0, "Pulley"),
    _detail(2, 1, "2026-05-31", "C", -15, 0, "Pulley", True),
    _detail(3, 1, "2026-06-01", "C", 1000, 0, "Pulley"),
    _detail(4, 1, "2026-02-28", "C", 1000, 0, "Pulley"),
    _detail(5, 1, "2026-04-01", "A", 1000, 0, "Pulley", True, " \t"),
    _detail(6, 1, "2026-04-01", "C", 1000, 0, "Spindle"),
    # Work order 2 was requested on 2026-01-31: 30 days later is 2 March, 31 days later 3 March.
    _detail(7, 2, "2026-03-02", "C", 0, 0, "Piston"),
    _detail(8, 2, "2026-03-03", "C", 0, 0, "Piston"),
    _detail(9, 2, "2026-01-01", "C", 0, 0, "Piston"),
    _detail(10, 2, "2026-12-01", "K", 0, 0, "Piston"),
    _detail(11, 3, "2026-02-02", "A", 0, 0, "Spindle", True),
    _detail(12, 3, "2026-02-02", "A", 0, 0, "Spindle", True, ""),
    _detail(13, 3, "2026-02-02", "Q", 0, 0, "Spindle", True),
    _detail(14, 4, "2026-02-02", "A", 0, 0, "Spindle", True),
    _detail(15, 3, "2026-02-02", "A", 0, 0, "Spindle", False, "belt changed"),
]


HEATH_ORDERS = [
    (1, "2026-07-01", 100000, "Heath"),
    (2, "2026-12-31", 250000, "Heath"),
    (3, "2026-06-30", 500000, "Heath"),
    (4, "2027-01-01", 500000, "Heath"),
    (5, "2026-08-01", 99999, "Heath"),
    (6, "2026-08-01", -500000, "Heath"),
    (7, "2026-08-01", 500000, "Heath"),
    (8, "2026-08-01", 500000, "Heath"),
    (9, "2026-08-01", 500000, "Basin"),
]
HEATH_OPERATIONS = [
    _detail(1, 1, "2026-07-02", "K", 0, 0, "Spindle"),
    _detail(2, 1, "2026-07-03", "K", 0, 0, "Pulley"),
    _detail(3, 2, "2025-01-01", "K", 0, 0, "Piston"),
    _detail(4, 2, "2027-01-02", "C", 0, 0, "Piston"),
    _detail(5, 3, "2026-07-02", "K", 0, 0, "Spindle"),
    _detail(6, 4, "2026-07-02", "K", 0, 0, "Spindle"),
    _detail(7, 5, "2026-07-02", "K", 0, 0, "Spindle"),
    _detail(8, 6, "2026-07-02", "K", 0, 0, "Spindle"),
    _detail(9, 7, "2026-07-02", "C", 0, 0, "Spindle"),
    _detail(10, 9, "2026-07-02", "K", 0, 0, "Spindle"),
]


def test_52_heath_work_orders_with_a_cancelled_operation() -> None:
    assert _both_orders(52, 0, (HEATH_ORDERS, HEATH_OPERATIONS)) == 2


def test_52_basin_minus_orchard_can_be_negative() -> None:
    assert _both_orders(52, 1, (ORDERS, OPERATIONS)) == 2 - 3


def test_52_more_than_thirty_days_after_request() -> None:
    # Work order 1: operations 1 to 4 and 6 are completed, all later than 31 January.
    assert _both_orders(52, 2, (ORDERS, OPERATIONS)) == 5 + 1


def test_52_region_with_largest_authorised_total() -> None:
    # Basin, Heath and Orchard each total 300: Basin comes first alphabetically.
    assert _both_orders(52, 3, (ORDERS, OPERATIONS)) == 1
    orders = [*ORDERS, (6, "2026-02-01", 1, "Orchard")]
    assert _both_orders(52, 3, (orders, OPERATIONS)) == 2


CHECKS = [
    # Ridge power faults: two thin checks on 1 March, 15 readings on 2 March, none on 3 March.
    _detail(1, 1, "2024-03-01", "E", 14, 0, "Ridge"),
    _detail(2, 1, "2024-03-01", "E", -3, 0, "Ridge"),
    _detail(3, 1, "2024-03-02", "E", 15, 0, "Ridge"),
    _detail(4, 1, "2024-03-03", "E", 0, 0, "Ridge"),
    _detail(5, 1, "2024-03-04", "L", 3, 0, "Ridge"),
    _detail(6, 1, "2024-03-05", "E", 3, 0, "Dune"),
    # Prairie: station 2 fails on two days, station 3 on one, station 4 fails at Ridge only.
    _detail(7, 2, "2024-06-01", "D", 0, 0, "Prairie"),
    _detail(8, 2, "2024-06-01", "L", 0, 0, "Prairie"),
    _detail(9, 2, "2024-06-02", "W", 0, 0, "Prairie"),
    _detail(10, 3, "2024-06-01", "E", 0, 0, "Prairie"),
    _detail(11, 3, "2024-06-02", "V", 0, 0, "Prairie"),
    _detail(12, 3, "2024-06-03", "V", 0, 0, "Prairie"),
    _detail(13, 4, "2024-06-01", "L", 20, 0, "Ridge"),
    _detail(14, 4, "2024-06-02", "L", 20, 0, "Ridge"),
    _detail(15, 4, "2024-06-03", "L", 20, 0, "Ridge"),
    # Marsh leaks: three days in a row across a leap day, a gap on 2 March, then two days.
    _detail(16, 7, "2024-02-28", "W", 0, 0, "Marsh"),
    _detail(17, 7, "2024-02-29", "W", 0, 0, "Marsh"),
    _detail(18, 7, "2024-03-01", "W", 0, 0, "Marsh"),
    _detail(19, 7, "2024-03-01", "W", 0, 0, "Marsh"),
    _detail(20, 7, "2024-03-02", "W", 0, 0, "Dune"),
    _detail(29, 7, "2024-03-02", "L", 0, 0, "Marsh"),
    _detail(30, 7, "2024-03-03", "W", 0, 0, "Marsh"),
    _detail(31, 7, "2024-03-04", "W", 0, 0, "Marsh"),
    # Marsh hold days: two markers on 10 May and on 9 May, one on 8 May.
    _detail(21, 8, "2024-05-10", "W", 0, 40, "Marsh", True, "HOLD"),
    _detail(22, 8, "2024-05-10", "V", 0, 1000, "Marsh", True, "HOLD"),
    _detail(23, 8, "2024-05-09", "L", 0, -70, "Marsh", True, "HOLD"),
    _detail(24, 8, "2024-05-09", "V", 0, 1000, "Marsh", True, "HOLD"),
    _detail(25, 8, "2024-05-08", "L", 0, 5000, "Marsh", True, "HOLD"),
    _detail(26, 9, "2024-05-09", "E", 0, 20, "Prairie", False, "hold"),
    _detail(27, 9, "2024-05-09", "V", 0, 1000, "Prairie"),
    _detail(28, 9, "2024-05-10", "D", 0, 300, "Dune", True, "HOLD"),
]


def test_53_days_with_a_thin_power_fault_check() -> None:
    assert _both_orders(53, 0, (CHECKS,)) == 2


def test_53_most_failed_days_of_one_prairie_station() -> None:
    assert _both_orders(53, 1, (CHECKS,)) == 2
    assert _both_orders(53, 1, ([CHECKS[10], CHECKS[12]],)) == 0


def test_53_longest_run_of_leak_days() -> None:
    assert _both_orders(53, 2, (CHECKS,)) == 3
    assert _both_orders(53, 2, ([CHECKS[15], CHECKS[21]],)) == 1
    across_new_year = [
        _detail(1, 1, "2025-12-31", "W", 0, 0, "Marsh"),
        _detail(2, 1, "2026-01-01", "W", 0, 0, "Marsh"),
    ]
    assert _both_orders(53, 2, (across_new_year,)) == 2


def test_53_adjustments_on_heaviest_hold_day() -> None:
    assert _both_orders(53, 3, (CHECKS,)) == -70 + 20
    without_marker = [row for row in CHECKS if not (row[7] == "Marsh" and row[8])]
    assert _both_orders(53, 3, (without_marker,)) == 0


@pytest.mark.parametrize(
    ("domain", "visible"),
    [(51, ([],)), (52, ([], [])), (52, (ORDERS, [])), (53, ([],))],
)
def test_empty_populations_give_zero(domain: int, visible: tuple[list[tuple], ...]) -> None:
    for index in range(4):
        result = pipeline_six_sqlite.answer(domain, index, visible)
        assert type(result) is int
        assert result == 0


@pytest.mark.parametrize(("domain", "index"), [(50, 0), (54, 1), (51, 4), (52, -1), (53, 5)])
def test_unknown_domain_or_index_is_refused(domain: int, index: int) -> None:
    with pytest.raises(ValueError):
        pipeline_six_sqlite.answer(domain, index, ([], []))
