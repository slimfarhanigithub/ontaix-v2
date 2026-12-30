"""Tests of the plain Python reference on small invented rows."""

import pytest

from trial import pipeline_six_python


def _d(i, entity, day, code, qty, cents, place, cond=False, note=None):
    return (i, entity, day, code, qty, cents, note, place, cond)


def _both(domain, index, visible):
    forward = pipeline_six_python.answer(domain, index, visible)
    backward = pipeline_six_python.answer(domain, index, tuple(list(reversed(t)) for t in visible))
    assert type(forward) is int
    assert forward == backward
    return forward


def test_unknown_domain_and_index_raise():
    with pytest.raises(ValueError):
        pipeline_six_python.answer(50, 0, ([],))
    with pytest.raises(ValueError):
        pipeline_six_python.answer(51, 4, ([],))
    with pytest.raises(ValueError):
        pipeline_six_python.answer(52, -1, ([], []))


@pytest.mark.parametrize(("domain", "empty"), [(51, ([],)), (52, ([], [])), (53, ([],))])
def test_empty_population_gives_zero(domain, empty):
    for index in range(4):
        assert _both(domain, index, empty) == 0


def test_51_0_longest_cheap_madder_scour():
    rows = [
        _d(1, 1, "2026-01-01", "S", 400, 9999, "Madder"),
        _d(2, 1, "2026-01-01", "S", 900, 10000, "Madder"),
        _d(3, 1, "2026-01-01", "S", 300, -50, "Madder"),
        _d(4, 1, "2026-01-01", "B", 800, 10, "Madder"),
        _d(5, 1, "2026-01-01", "S", 700, 10, "Amber"),
    ]
    assert _both(51, 0, (rows,)) == 400
    assert _both(51, 0, ([_d(1, 1, "2026-01-01", "S", -20, 5, "Madder")],)) == -20


def test_51_1_spread_of_fixed_metres_with_absent_house():
    rows = [
        _d(1, 1, "2026-01-01", "X", 300, 1, "Amber"),
        _d(2, 1, "2026-01-01", "X", -100, 1, "Amber"),
        _d(3, 1, "2026-01-01", "X", 500, 1, "Madder"),
        _d(4, 1, "2026-01-01", "X", 50, 1, "Lichen"),
        _d(5, 1, "2026-01-01", "T", 999, 1, "Flax"),
    ]
    assert _both(51, 1, (rows,)) == 500
    negative = [_d(1, 1, "2026-01-01", "X", -40, 1, h) for h in ("Amber", "Madder", "Lichen")]
    negative.append(_d(2, 1, "2026-01-01", "X", -10, 1, "Flax"))
    assert _both(51, 1, (negative,)) == 30


def test_51_2_distinct_weekend_days_in_range():
    rows = [
        _d(1, 1, "2026-04-04", "B", 1, 1, "Amber"),
        _d(2, 2, "2026-04-04", "B", 1, 1, "Amber"),
        _d(3, 1, "2026-04-05", "B", 1, 1, "Amber"),
        _d(4, 1, "2026-04-06", "B", 1, 1, "Amber"),
        _d(5, 1, "2026-03-29", "B", 1, 1, "Amber"),
        _d(6, 1, "2026-07-04", "B", 1, 1, "Amber"),
        _d(7, 1, "2026-06-28", "B", 1, 1, "Madder"),
        _d(8, 1, "2026-06-27", "T", 1, 1, "Amber"),
    ]
    assert _both(51, 2, (rows,)) == 2


def test_51_3_tie_on_cost_takes_lower_batch():
    rows = [
        _d(1, 7, "2026-01-01", "S", 1, 500, "Amber", cond=True),
        _d(2, 7, "2026-01-01", "S", 1, 500, "Flax", cond=True),
        _d(3, 3, "2026-01-01", "S", 1, 1200, "Amber", cond=True),
        _d(4, 3, "2026-01-01", "S", 1, -200, "Madder", cond=False),
        _d(5, 9, "2026-01-01", "S", 1, 999, "Lichen", cond=True),
    ]
    assert _both(51, 3, (rows,)) == 1


def test_52_0_heath_orders_with_a_cancelled_operation():
    parents = [
        (1, "2026-07-01", 100000, "Heath"),
        (2, "2026-12-31", 250000, "Heath"),
        (3, "2026-06-30", 500000, "Heath"),
        (4, "2026-08-01", 99999, "Heath"),
        (5, "2026-08-01", 500000, "Basin"),
        (6, "2026-08-01", 500000, "Heath"),
        (7, "2026-09-01", -200000, "Heath"),
    ]
    details = [
        _d(1, 1, "2026-07-02", "K", 1, 0, "Spindle"),
        _d(2, 1, "2026-07-03", "K", 1, 0, "Pulley"),
        _d(3, 2, "2027-01-02", "K", 1, 0, "Piston"),
        _d(4, 3, "2026-07-02", "K", 1, 0, "Spindle"),
        _d(5, 4, "2026-08-02", "K", 1, 0, "Spindle"),
        _d(6, 5, "2026-08-02", "K", 1, 0, "Spindle"),
        _d(7, 6, "2026-08-02", "C", 1, 0, "Spindle"),
        _d(8, 7, "2026-09-02", "K", 1, 0, "Spindle"),
    ]
    assert _both(52, 0, (parents, details)) == 2


def test_52_1_basin_minus_orchard():
    parents = [(1, "2026-01-01", 0, "Basin"), (2, "2026-01-01", 0, "Orchard"), (3, "2026-01-01", 0, "Heath")]
    details = [
        _d(1, 1, "2026-01-02", "C", 1, 0, "Spindle", cond=True),
        _d(2, 2, "2026-01-02", "Q", 1, 0, "Pulley", cond=True),
        _d(3, 2, "2026-01-02", "K", 1, 0, "Piston", cond=True),
        _d(4, 1, "2026-01-02", "C", 1, 0, "Spindle", cond=False),
        _d(5, 3, "2026-01-02", "C", 1, 0, "Spindle", cond=True),
    ]
    assert _both(52, 1, (parents, details)) == -1


def test_52_2_strictly_more_than_thirty_days():
    parents = [(1, "2026-01-31", 0, "Basin")]
    details = [
        _d(1, 1, "2026-03-02", "C", 1, 0, "Spindle"),
        _d(2, 1, "2026-03-03", "C", 1, 0, "Spindle"),
        _d(3, 1, "2026-03-04", "A", 1, 0, "Spindle"),
        _d(4, 1, "2025-01-01", "C", 1, 0, "Spindle"),
    ]
    assert _both(52, 2, (parents, details)) == 1


def test_52_3_region_tie_alphabetical_and_orders_without_operations():
    parents = [
        (1, "2026-01-01", 300, "Orchard"),
        (2, "2026-01-01", 200, "Basin"),
        (3, "2026-01-01", 100, "Basin"),
        (4, "2026-01-01", -50, "Heath"),
    ]
    details = [
        _d(1, 1, "2026-01-02", "A", 1, 0, "Spindle", cond=True),
        _d(2, 2, "2026-01-02", "A", 1, 0, "Spindle", cond=True),
        _d(3, 2, "2026-01-02", "A", 1, 0, "Pulley", cond=True),
        _d(4, 2, "2026-01-02", "A", 1, 0, "Pulley", cond=False),
        _d(5, 2, "2026-01-02", "C", 1, 0, "Pulley", cond=True),
    ]
    assert _both(52, 3, (parents, details)) == 2


def test_53_0_distinct_days_of_thin_ridge_power_faults():
    rows = [
        _d(1, 1, "2026-01-01", "E", 14, 0, "Ridge"),
        _d(2, 2, "2026-01-01", "E", 3, 0, "Ridge"),
        _d(3, 1, "2026-01-02", "E", -5, 0, "Ridge"),
        _d(4, 1, "2026-01-03", "E", 15, 0, "Ridge"),
        _d(5, 1, "2026-01-04", "D", 1, 0, "Ridge"),
        _d(6, 1, "2026-01-05", "E", 1, 0, "Dune"),
    ]
    assert _both(53, 0, (rows,)) == 2


def test_53_1_worst_prairie_station_by_failed_days():
    rows = [
        _d(1, 1, "2026-01-01", "L", 1, 0, "Prairie"),
        _d(2, 1, "2026-01-01", "D", 1, 0, "Prairie"),
        _d(3, 1, "2026-01-02", "W", 1, 0, "Prairie"),
        _d(4, 1, "2026-01-03", "V", 1, 0, "Prairie"),
        _d(5, 2, "2026-01-01", "E", 1, 0, "Prairie"),
        _d(6, 2, "2026-01-02", "E", 1, 0, "Prairie"),
        _d(7, 2, "2026-01-03", "E", 1, 0, "Ridge"),
        _d(8, 2, "2026-01-04", "E", 1, 0, "Ridge"),
        _d(9, 3, "2026-01-05", "V", 1, 0, "Prairie"),
    ]
    assert _both(53, 1, (rows,)) == 2
    assert _both(53, 1, ([rows[3]],)) == 0


def test_53_2_longest_marsh_leak_streak():
    rows = [
        _d(1, 1, "2024-02-28", "W", 1, 0, "Marsh"),
        _d(2, 2, "2024-02-29", "W", 1, 0, "Marsh"),
        _d(3, 3, "2024-02-29", "W", 1, 0, "Marsh"),
        _d(4, 1, "2024-03-01", "W", 1, 0, "Marsh"),
        _d(5, 1, "2024-03-03", "W", 1, 0, "Marsh"),
        _d(6, 1, "2024-03-02", "D", 1, 0, "Marsh"),
        _d(7, 1, "2024-03-02", "W", 1, 0, "Dune"),
        _d(8, 1, "2024-12-31", "W", 1, 0, "Marsh"),
        _d(9, 1, "2025-01-01", "W", 1, 0, "Marsh"),
    ]
    assert _both(53, 2, (rows,)) == 3
    assert _both(53, 2, ([rows[0]],)) == 1


def test_53_3_heaviest_hold_day_then_non_passed_adjustments():
    rows = [
        _d(1, 1, "2026-02-01", "V", 1, 7, "Marsh", cond=True),
        _d(2, 2, "2026-02-01", "D", 1, 100, "Marsh", cond=True),
        _d(3, 1, "2026-02-03", "V", 1, 1, "Marsh", cond=True),
        _d(4, 1, "2026-02-03", "V", 1, 1, "Marsh", cond=True),
        _d(5, 1, "2026-02-01", "L", 1, -30, "Ridge"),
        _d(6, 1, "2026-02-01", "V", 1, 500, "Dune"),
        _d(7, 1, "2026-02-03", "E", 1, 9000, "Dune"),
        _d(8, 1, "2026-02-02", "E", 1, 5, "Dune", cond=True),
    ]
    assert _both(53, 3, (rows,)) == 70
