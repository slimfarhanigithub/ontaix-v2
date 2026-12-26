"""Small, hand-worked examples for the numerical intent questions."""

import pytest

from trial.intent_sqlite import answer


def _row(
    row_id: int,
    entity: int,
    status: str,
    area: str,
    cents: int = 0,
    *,
    units: int = 1,
    day: str = "2024-01-01",
    note: str | None = None,
    verified: bool = False,
) -> tuple:
    return row_id, entity, day, status, units, cents, note, area, verified


@pytest.mark.parametrize("domain", [51, 52, 53])
@pytest.mark.parametrize("index", range(4))
def test_empty_tables(domain: int, index: int) -> None:
    result = answer(domain, index, ([], []) if domain == 52 else ([],))
    assert type(result) is int and result == 0


@pytest.mark.parametrize("domain,index", [(51, 4), (52, 4), (53, 4), (53, -1), (50, 0), (51, False)])
def test_unknown_question(domain: int, index: int) -> None:
    with pytest.raises(ValueError):
        answer(domain, index, ())


def test_small_lots_keep_missing_notes_and_signed_costs() -> None:
    rows = [
        _row(1, 1, "T", "Amber", 80, units=-50),
        _row(2, 1, "T", "Amber", -24, note="HOLD "),
        _row(3, 1, "T", "Amber", 70, note="ok\nHOLD\nagain", verified=True),
        _row(4, 2, "T", "Amber", 40, units=0),
        _row(5, 2, "T", "Amber", 90, units=-51),
        _row(6, 2, "X", "Amber", 30),
        _row(7, 2, "T", "Flax", 10),
    ]
    assert answer(51, 0, (rows,)) == 56


def test_fixed_costs_require_both_houses_and_strict_net_difference() -> None:
    rows = [
        _row(1, 1, "X", "Madder", 5),
        _row(2, 1, "X", "Madder", -6),
        _row(3, 1, "X", "Lichen", -2),
        _row(4, 2, "X", "Madder", 5),
        _row(5, 2, "X", "Lichen", 5),
        _row(6, 2, "T", "Madder", 2),
        _row(7, 3, "X", "Madder", 9),
        _row(8, 4, "X", "Lichen", -1),
    ]
    assert answer(51, 1, (rows,)) == 1


def test_turnaround_requires_flax_on_both_days_and_counts_each_batch_once() -> None:
    rows = [
        _row(1, 1, "R", "Flax", day="2024-03-01"),
        _row(2, 1, "T", "Flax", day="2024-02-29"),
        _row(3, 1, "T", "Flax", day="2023-12-31"),
        _row(4, 1, "R", "Flax", day="2024-01-01"),
        _row(5, 2, "T", "Flax", day="2024-02-28"),
        _row(6, 2, "R", "Flax", day="2024-03-01"),
        _row(7, 3, "T", "Flax", day="2024-01-01"),
        _row(8, 3, "R", "Flax", day="2024-01-02"),
        _row(9, 4, "T", "Flax", day="2023-12-31"),
        _row(10, 4, "R", "Amber", day="2024-01-01"),
    ]
    assert answer(51, 2, (rows,)) == 1


def test_hold_window_uses_first_later_fix_and_offsets_only_within_batch_and_house() -> None:
    rows = [
        _row(1, 1, "X", "Flax", 90, day="2024-01-04"),
        _row(2, 1, "X", "Amber", 70, note="HOLD", verified=True),
        _row(3, 1, "T", "Amber", 30, day="2024-01-02", note="HOLD", verified=True),
        _row(4, 1, "X", "Flax", -80, day="2024-01-03"),
        _row(5, 1, "R", "Amber", -10, day="2024-01-03"),
        _row(6, 2, "R", "Amber", 15, note="HOLD", verified=True),
        _row(7, 2, "X", "Amber", -25, day="2024-01-02"),
        _row(8, 3, "R", "Amber", 10, note="HOLD", verified=True),
        _row(9, 3, "S", "Amber", 50, day="2024-01-02"),
        _row(10, 4, "X", "Amber", 40, day="2024-01-02"),
    ]
    assert answer(51, 3, (rows,)) == 20


def test_invoice_uses_authorisation_region_and_verified_blank_condition() -> None:
    orders = [
        (1, "2024-01-01", 25000, "Iron Valley"),
        (2, "2024-01-01", 24999, "Iron Valley"),
        (3, "2024-01-01", 30000, "Basin"),
    ]
    rows = [
        _row(1, 1, "C", "Spindle", 90, verified=True),
        _row(2, 1, "C", "Spindle", -20, note=" \t", verified=True),
        _row(3, 1, "C", "Spindle", 30, note="\n"),
        _row(4, 1, "C", "Pulley", 30, verified=True),
        _row(5, 1, "A", "Spindle", 30, verified=True),
        _row(6, 2, "C", "Spindle", 30, verified=True),
        _row(7, 3, "C", "Spindle", 30, verified=True),
    ]
    assert answer(52, 0, (orders, rows)) == 70


def test_workshop_comparison_requires_both_strict_inequalities() -> None:
    orders = [
        (1, "2024-01-01", 0, "Basin"),
        (2, "2024-01-01", 0, "Basin"),
        (3, "2024-01-01", 0, "Basin"),
        (4, "2024-01-01", 0, "Basin"),
    ]
    rows = [
        _row(1, 1, "C", "Spindle", 8, units=6),
        _row(2, 1, "C", "Spindle", -5, units=-2),
        _row(3, 1, "C", "Pulley", 4, units=3),
        _row(4, 1, "P", "Spindle", 100, units=1),
        _row(5, 2, "C", "Spindle", 1, units=3),
        _row(6, 2, "C", "Pulley", 4, units=3),
        _row(7, 3, "C", "Spindle", 4, units=5),
        _row(8, 3, "C", "Pulley", 4, units=3),
        _row(9, 4, "C", "Spindle", -1, units=3),
    ]
    assert answer(52, 1, (orders, rows)) == 1


def test_opening_fortnight_includes_orders_without_starts_and_allows_later_start() -> None:
    orders = [
        (1, "2024-02-29", 0, "Basin"),
        (2, "2024-02-16", 0, "Basin"),
        (3, "2024-03-01", 0, "Basin"),
        (4, "2024-02-18", 0, "Basin"),
    ]
    rows = [
        _row(1, 1, "A", "Spindle", day="2024-03-01"),
        _row(2, 1, "A", "Pulley", day="2024-03-01"),
        _row(3, 3, "A", "Spindle", day="2024-03-02"),
        _row(4, 4, "A", "Spindle", day="2024-02-19"),
        _row(5, 4, "A", "Pulley", day="2024-02-18"),
    ]
    assert answer(52, 2, (orders, rows)) == 1


def test_top_up_offsets_by_region_including_orders_without_completions() -> None:
    orders = [
        (1, "2024-01-01", 50, "Basin"),
        (2, "2024-01-01", 10, "Basin"),
        (3, "2024-01-01", 200, "Heath"),
        (4, "2024-01-01", -5, "Orchard"),
    ]
    rows = [
        _row(1, 1, "C", "Pulley", 100),
        _row(2, 1, "C", "Piston", -20),
        _row(3, 2, "P", "Spindle", 400),
    ]
    assert answer(52, 3, (orders, rows)) == 25


def test_gross_passed_adjustments_include_both_signed_thresholds() -> None:
    rows = [
        _row(1, 1, "V", "Dune", 50),
        _row(2, 1, "V", "Prairie", -50),
        _row(3, 1, "V", "Prairie", -49),
        _row(4, 2, "V", "Marsh", 120),
        _row(5, 2, "D", "Dune", 120),
    ]
    assert answer(53, 0, (rows,)) == 100


def test_workload_counts_checks_above_each_stations_unrounded_active_day_mean() -> None:
    rows = [
        _row(1, 1, "D", "Dune"),
        _row(2, 1, "D", "Marsh"),
        _row(3, 1, "L", "Ridge", day="2024-01-10"),
        _row(4, 1, "V", "Marsh", day="2024-01-10"),
        _row(5, 1, "W", "Dune", day="2024-02-01"),
        _row(6, 2, "E", "Dune"),
        _row(7, 2, "W", "Dune"),
        _row(8, 2, "V", "Ridge"),
        _row(9, 3, "D", "Dune"),
        _row(10, 3, "L", "Dune", day="2024-01-03"),
    ]
    # Station 1 has daily counts 2, 2, 1. The other stations have no variation.
    assert answer(53, 1, (rows,)) == 4


def test_power_fault_months_distinguish_years_and_both_weekend_days() -> None:
    rows = [
        _row(1, 1, "E", "Dune", day="2024-01-05"),
        _row(2, 2, "E", "Dune", day="2024-01-06"),
        _row(3, 1, "E", "Dune", day="2025-01-05"),
        _row(4, 2, "E", "Dune", day="2025-01-06"),
        _row(5, 1, "E", "Dune", day="2024-02-02"),
        _row(6, 1, "E", "Marsh", day="2024-02-03"),
        _row(7, 1, "D", "Dune", day="2024-02-03"),
    ]
    assert answer(53, 2, (rows,)) == 2


def test_reserve_applies_threshold_once_per_station_after_netting_daily() -> None:
    rows = [
        _row(1, 1, "E", "Dune", 200),
        _row(2, 1, "D", "Ridge", -80),
        _row(3, 1, "L", "Ridge", 130, day="2024-01-02"),
        _row(4, 2, "V", "Dune", 100),
        _row(5, 3, "E", "Prairie", -300),
        _row(6, 4, "V", "Dune", 80),
        _row(7, 4, "W", "Estuary", 60),
    ]
    assert answer(53, 3, (rows,)) == 70
