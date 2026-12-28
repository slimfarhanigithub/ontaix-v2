"""Hand-checked examples for the operation-five Python reference."""

import pytest

from trial.op_python import answer


@pytest.mark.parametrize("d", [51, 52, 53])
@pytest.mark.parametrize("i", [0, 1, 2, 3])
def test_empty_visible_population(d: int, i: int) -> None:
    result = answer(d, i, ([], []) if d == 52 else ([],))
    assert type(result) is int
    assert result == 0


@pytest.mark.parametrize(
    ("d", "i"),
    [(50, 0), (54, 2), (True, 1), (51, False), (51, -1), (51, 4), (52, 4), (53, 4), (53, 5)],
)
def test_unknown_codes_and_unanswerable_questions(d: int, i: int) -> None:
    with pytest.raises(ValueError):
        answer(d, i, ([], []) if d == 52 else ([],))


def test_fixed_metres_use_the_cost_floor_per_treatment() -> None:
    treatments = [
        (1, 1, "2024-01-03", "X", 7, 500, None, "Amber", False),
        (2, 1, "2024-01-03", "X", -2, 900, "ok", "Flax", False),
        (3, 1, "2024-01-03", "X", 4, 499, None, "Amber", False),
        (4, 1, "2024-01-03", "X", 5, 550, "review\nHOLD\nagain", "Flax", True),
        (5, 2, "2024-01-03", "T", 6, 600, None, "Amber", False),
        (6, 2, "2024-01-03", "X", 3, 750, None, "Lichen", False),
    ]
    assert answer(51, 0, (treatments,)) == 5


def test_both_houses_required_even_for_zero_or_negative_totals() -> None:
    treatments = [
        (1, 1, "2024-01-03", "B", 1, 0, None, "Madder", False),
        (2, 1, "2024-01-04", "R", 2, 1, None, "Lichen", False),
        (3, 2, "2024-01-03", "B", 1, 7, None, "Madder", False),
        (4, 2, "2024-01-04", "R", 1, 10, None, "Lichen", False),
        (5, 2, "2024-01-05", "R", 1, -3, None, "Lichen", False),
        (6, 3, "2024-01-03", "X", 2, 10, None, "Lichen", False),
        (7, 4, "2024-01-03", "X", 2, -8, None, "Madder", False),
        (8, 5, "2024-01-03", "X", 2, -8, None, "Madder", False),
        (9, 5, "2024-01-03", "X", 2, -5, None, "Lichen", False),
    ]
    assert answer(51, 1, (treatments,)) == 2


def test_consecutive_month_boundaries_count_once_per_batch() -> None:
    treatments = [
        (1, 1, "2024-03-01", "X", 4, 1, None, "Flax", False),
        (2, 1, "2024-02-29", "X", 3, 2, None, "Amber", False),
        (3, 1, "2024-02-29", "X", 2, 3, None, "Amber", False),
        (4, 1, "2024-04-01", "X", 3, 5, None, "Madder", False),
        (5, 1, "2024-03-31", "X", 3, 8, None, "Amber", False),
        (6, 2, "2023-12-31", "X", 1, 1, None, "Lichen", False),
        (7, 2, "2024-01-01", "X", 1, 1, None, "Lichen", False),
        (8, 3, "2024-02-28", "X", 1, 1, None, "Lichen", False),
        (9, 3, "2024-03-01", "X", 1, 1, None, "Lichen", False),
        (10, 4, "2024-03-01", "X", 1, 1, None, "Lichen", False),
        (11, 4, "2024-03-02", "X", 1, 1, None, "Lichen", False),
        (12, 5, "2024-02-29", "X", 1, 1, None, "Lichen", False),
        (13, 5, "2024-03-01", "X", 1, 1, None, "Flax", False),
    ]
    assert answer(51, 2, (treatments,)) == 3


def test_largest_increase_is_between_adjacent_daily_totals_per_batch() -> None:
    treatments = [
        (1, 1, "2024-01-12", "X", 4, 15, None, "Amber", False),
        (2, 1, "2024-01-03", "X", 4, 4, None, "Amber", False),
        (3, 1, "2024-01-12", "R", 5, -5, None, "Flax", False),
        (4, 1, "2024-02-01", "B", 3, 16, None, "Amber", False),
        (5, 2, "2024-01-01", "X", 3, -9, None, "Amber", False),
        (6, 2, "2024-03-01", "X", 3, -7, None, "Amber", False),
        (7, 3, "2024-02-01", "X", 3, 50, None, "Lichen", False),
        (8, 3, "2024-02-03", "X", 3, 20, None, "Lichen", False),
        (9, 4, "2024-01-03", "X", 3, 75, None, "Madder", False),
    ]
    # 4, 10, 16 gives 6 once. -9, -7 gives 2. The other batches contribute zero.
    assert answer(51, 3, (treatments,)) == 8


def test_pulley_charge_is_signed_and_minutes_use_a_half_open_interval() -> None:
    orders = [(1, "2024-01-01", 100, "Basin")]
    operations = [
        (1, 1, "2024-01-02", "A", 30, -40, None, "Pulley", True),
        (2, 1, "2024-01-02", "P", 89, 15, " ", "Pulley", True),
        (3, 1, "2024-01-02", "P", 90, 50, None, "Pulley", True),
        (4, 1, "2024-01-02", "A", 29, 50, None, "Pulley", True),
        (5, 1, "2024-01-02", "C", 40, 50, None, "Pulley", True),
        (6, 1, "2024-01-02", "A", 40, 50, "ok", "Pulley", False),
        (7, 1, "2024-01-02", "P", 45, 50, None, "Piston", True),
    ]
    assert answer(52, 0, (orders, operations)) == -25


def test_regional_spread_counts_each_order_once_and_includes_empty_regions() -> None:
    orders = [
        (1, "2024-01-01", 120, "Basin"),
        (2, "2024-01-01", -30, "Basin"),
        (3, "2024-01-01", 70, "Heath"),
        (4, "2024-01-01", 40, "Iron Valley"),
        (5, "2024-01-01", 80, "Orchard"),
        (6, "2024-01-01", 800, "Basin"),
    ]
    operations = [
        (1, 1, "2024-01-02", "C", 30, 50, None, "Piston", True),
        (2, 1, "2024-01-03", "C", 40, 20, None, "Pulley", True),
        (3, 2, "2024-01-04", "C", 30, 60, None, "Pulley", True),
        (4, 3, "2024-01-04", "C", 10, 5, None, "Spindle", True),
        (5, 4, "2024-01-04", "C", 10, 5, None, "Spindle", True),
        (6, 6, "2024-01-02", "A", 40, 50, None, "Pulley", True),
    ]
    assert answer(52, 1, (orders, operations)) == 90
    operations.append((7, 5, "2024-01-05", "C", 30, 20, None, "Piston", True))
    assert answer(52, 1, (orders, operations)) == 50


def test_spindle_weekend_minutes_use_monday_weeks_and_strict_comparison() -> None:
    orders = [(1, "2024-12-01", 5, "Basin"), (2, "2024-12-01", 8, "Heath")]
    operations = [
        (1, 1, "2024-12-30", "A", 10, 0, None, "Spindle", True),
        (2, 2, "2025-01-04", "A", 6, 0, None, "Spindle", True),
        (3, 2, "2025-01-05", "P", 4, 0, None, "Spindle", True),
        (4, 2, "2025-01-10", "C", 9, 0, None, "Spindle", True),
        (5, 1, "2025-01-11", "A", 6, 0, None, "Spindle", True),
        (6, 2, "2025-01-12", "P", 5, 0, None, "Spindle", True),
        (7, 2, "2025-01-09", "A", 8, 0, None, "Piston", True),
        (8, 1, "2025-01-19", "C", 1, 0, None, "Spindle", True),
        (9, 2, "2025-01-22", "C", 1, 0, None, "Spindle", True),
        (10, 2, "2025-01-25", "A", -2, 0, None, "Spindle", True),
    ]
    # The first week ties at 10. Only the next two win, 11 to 9 and 1 to 0.
    assert answer(52, 2, (orders, operations)) == 2


def test_piston_qualifies_the_order_but_every_workshop_affects_the_overrun() -> None:
    orders = [
        (1, "2024-01-01", 100, "Basin"),
        (2, "2024-01-01", 80, "Heath"),
        (3, "2024-01-01", 50, "Orchard"),
        (4, "2024-01-01", -30, "Basin"),
    ]
    operations = [
        (1, 1, "2024-01-02", "C", 10, 70, None, "Piston", True),
        (2, 1, "2024-01-03", "C", 10, 20, None, "Piston", True),
        (3, 1, "2024-01-04", "C", 20, 50, None, "Pulley", True),
        (4, 1, "2024-01-05", "C", 10, -5, None, "Spindle", True),
        (5, 1, "2024-01-04", "P", 10, 90, None, "Piston", True),
        (6, 2, "2024-01-05", "C", 10, 10, None, "Piston", True),
        (7, 3, "2024-01-05", "C", 10, 95, None, "Pulley", True),
        (8, 3, "2024-01-04", "A", 10, 20, None, "Piston", True),
        (9, 4, "2024-01-04", "C", 10, -15, None, "Piston", True),
    ]
    # Orders 1 and 4 exceed their budgets by 35 and 15.
    assert answer(52, 3, (orders, operations)) == 50


def test_adjustment_cutoff_includes_missing_notes_but_excludes_exact_holds() -> None:
    checks = [
        (1, 1, "2024-01-03", "V", 1, -100, None, "Dune", False),
        (2, 1, "2024-01-03", "E", 1, -110, "HOLD ", "Estuary", False),
        (3, 1, "2024-01-03", "V", 1, -99, None, "Dune", False),
        (4, 1, "2024-01-03", "L", 1, -120, "HOLD", "Dune", True),
        (5, 1, "2024-01-03", "V", 1, -130, None, "Marsh", False),
        (6, 2, "2024-01-03", "D", 1, 100, None, "Estuary", False),
    ]
    assert answer(53, 0, (checks,)) == 2


def test_signal_loss_and_power_fault_counts_together_must_outnumber_passes() -> None:
    checks = [
        (1, 1, "2024-01-03", "L", 1, 0, None, "Dune", False),
        (2, 1, "2024-01-03", "E", 1, 0, None, "Marsh", False),
        (3, 1, "2024-01-03", "V", 3, 0, None, "Dune", False),
        (4, 2, "2024-01-03", "E", 2, 0, "HOLD", "Estuary", True),
        (5, 3, "2024-01-03", "L", 8, 0, None, "Dune", False),
        (6, 3, "2024-01-03", "V", 1, 0, None, "Dune", False),
        (7, 4, "2024-01-03", "W", 1, 0, None, "Dune", False),
    ]
    assert answer(53, 1, (checks,)) == 2


def test_weekend_drift_or_leak_counts_station_days_across_networks() -> None:
    checks = [
        (1, 1, "2024-01-05", "D", 1, 0, None, "Dune", False),
        (2, 1, "2024-01-06", "D", 1, 0, None, "Dune", False),
        (3, 1, "2024-01-06", "W", 1, 0, None, "Marsh", False),
        (4, 2, "2024-01-06", "W", 1, 0, None, "Marsh", False),
        (5, 1, "2024-01-07", "D", 1, 0, "HOLD", "Estuary", True),
        (6, 2, "2024-01-07", "L", 1, 0, None, "Marsh", False),
        (7, 2, "2024-01-08", "W", 1, 0, None, "Marsh", False),
    ]
    assert answer(53, 2, (checks,)) == 3


def test_monthly_cover_applies_each_deductible_after_netting_by_station() -> None:
    checks = [
        (1, 1, "2024-01-04", "D", 1, -400, None, "Dune", False),
        (2, 1, "2024-01-09", "L", 2, -300, "hold", "Marsh", False),
        (3, 1, "2024-01-31", "V", 3, 100, None, "Dune", False),
        (4, 1, "2024-01-31", "E", 4, -900, "HOLD", "Marsh", True),
        (5, 2, "2024-01-04", "L", 1, -525, None, "Dune", False),
        (6, 1, "2024-02-01", "L", 2, -500, None, "Dune", False),
        (7, 1, "2025-01-01", "L", 2, -80, None, "Dune", False),
        (8, 3, "2024-01-04", "V", 2, 1000, None, "Dune", False),
    ]
    # Only January 2024 qualifies, with losses of 600 and 525 cents.
    assert answer(53, 3, (checks,)) == 125
