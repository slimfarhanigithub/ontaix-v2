"""Hand-checked examples for the offline SQLite reference."""

import pytest

from trial.op_sqlite import answer


@pytest.mark.parametrize(
    ("domain", "index"),
    [(50, 0), (54, 0), (True, 1), (51, False), (53, True), (52, -1), (51, 4), (52, 4), (53, 4)],
)
def test_rejects_non_numeric_questions_and_invalid_codes(domain: int, index: int) -> None:
    with pytest.raises(ValueError):
        answer(domain, index, ([], []) if domain == 52 else ([],))


def test_fixed_metres_use_per_treatment_threshold_and_hold_flag() -> None:
    details = [
        (1, 1, "2024-01-08", "X", 7, 500, None, "Amber", False),
        (2, 1, "2024-01-08", "X", 3, 501, "ok", "Flax", False),
        (3, 1, "2024-01-08", "X", 1, 499, None, "Flax", False),
        (4, 2, "2024-01-08", "X", 2, 550, "a\nHOLD\nb", "Amber", True),
        (5, 2, "2024-01-08", "R", 9, 550, None, "Amber", False),
        (6, 3, "2024-01-08", "X", 5, 550, None, "Lichen", False),
    ]
    assert answer(51, 0, (details,)) == 10


def test_cost_comparison_requires_both_houses_and_excludes_ties() -> None:
    details = [
        (1, 1, "2024-01-08", "B", 2, -5, None, "Madder", False),
        (2, 1, "2024-01-08", "B", 2, -2, None, "Lichen", False),
        (3, 2, "2024-01-08", "B", 2, 8, None, "Madder", False),
        (4, 2, "2024-01-08", "B", 2, 9, None, "Lichen", False),
        (5, 2, "2024-01-09", "T", 2, -1, None, "Lichen", False),
        (6, 3, "2024-01-08", "T", 2, 1, None, "Lichen", False),
        (7, 4, "2024-01-08", "T", 2, -1, None, "Madder", False),
    ]
    assert answer(51, 1, (details,)) == 1


def test_counts_batch_once_across_adjacent_months_even_when_house_changes() -> None:
    details = [
        (1, 1, "2023-12-31", "T", 1, 0, None, "Lichen", False),
        (2, 1, "2024-01-01", "T", 1, 0, None, "Flax", False),
        (3, 1, "2024-01-31", "T", 1, 0, None, "Amber", False),
        (4, 1, "2024-02-01", "T", 1, 0, None, "Amber", False),
        (5, 2, "2024-02-29", "T", 1, 0, None, "Madder", False),
        (6, 2, "2024-03-01", "T", 1, 0, None, "Lichen", False),
        (7, 2, "2024-03-01", "B", 1, 0, None, "Lichen", False),
        (8, 3, "2024-02-28", "T", 1, 0, None, "Amber", False),
        (9, 3, "2024-03-01", "T", 1, 0, None, "Amber", False),
        (10, 4, "2024-02-29", "T", 1, 0, None, "Amber", False),
        (11, 4, "2024-04-01", "T", 1, 0, None, "Amber", False),
    ]
    assert answer(51, 2, (details,)) == 2


def test_largest_daily_cost_rise_counts_a_tied_maximum_once_and_ignores_declines() -> None:
    # Batch 1 has daily totals 10, 17, -4, 3. Batch 2 rises by one cent.
    details = [
        (1, 1, "2024-03-01", "X", 1, 3, None, "Flax", False),
        (2, 1, "2024-02-03", "B", 1, 20, None, "Lichen", False),
        (3, 1, "2024-02-03", "B", 1, -3, None, "Flax", False),
        (4, 1, "2024-01-01", "T", 1, 10, None, "Lichen", False),
        (5, 1, "2024-02-07", "B", 1, -4, None, "Amber", False),
        (6, 2, "2024-01-02", "B", 1, -3, None, "Amber", False),
        (7, 2, "2024-01-05", "T", 1, -2, None, "Amber", False),
        (8, 3, "2024-01-02", "B", 1, 7, None, "Amber", False),
        (9, 3, "2024-01-03", "B", 1, 1, None, "Amber", False),
        (10, 4, "2024-01-02", "B", 1, 70, None, "Amber", False),
    ]
    assert answer(51, 3, (details,)) == 8


def test_undocumented_pulley_charges_keep_signs_and_use_half_open_minutes() -> None:
    orders = [(1, "2024-02-01", 100, "Basin")]
    details = [
        (1, 1, "2024-02-01", "A", 30, -9, None, "Pulley", True),
        (2, 1, "2024-02-01", "P", 89, 6, "", "Pulley", True),
        (3, 1, "2024-02-01", "P", 90, 2, None, "Pulley", True),
        (4, 1, "2024-02-01", "A", 29, 2, None, "Pulley", True),
        (5, 1, "2024-02-01", "C", 40, 2, None, "Pulley", True),
        (6, 1, "2024-02-01", "P", 40, 2, "ok", "Pulley", False),
        (7, 1, "2024-02-01", "P", 40, 2, None, "Piston", True),
    ]
    assert answer(52, 0, (orders, details)) == -3


@pytest.mark.parametrize(("amount", "gap"), [(8, 16), (-8, 23)])
def test_regions_without_completions_contribute_zero_and_each_order_counts_once(
    amount: int, gap: int
) -> None:
    orders = [
        (1, "2024-02-01", amount, "Basin"),
        (2, "2024-02-01", amount, "Basin"),
        (3, "2024-02-01", 7, "Heath"),
        (4, "2024-02-01", -50, "Iron Valley"),
    ]
    details = [
        (1, 1, "2024-02-01", "C", 1, 1, None, "Pulley", True),
        (2, 1, "2024-02-01", "C", 1, 1, None, "Piston", True),
        (3, 2, "2024-02-01", "C", 1, 1, None, "Pulley", True),
        (4, 3, "2024-02-01", "C", 1, 1, None, "Spindle", True),
        (5, 4, "2024-02-01", "A", 1, 1, None, "Pulley", True),
    ]
    assert answer(52, 1, (orders, details)) == gap


@pytest.mark.parametrize(("last_status", "gap"), [("P", 9), ("C", 6)])
def test_region_with_only_paused_orders_still_contributes_zero(last_status: str, gap: int) -> None:
    orders = [
        (1, "2024-02-01", 3, "Basin"),
        (2, "2024-02-01", 5, "Heath"),
        (3, "2024-02-01", 9, "Iron Valley"),
        (4, "2024-02-01", 7, "Orchard"),
    ]
    details = [
        (1, 1, "2024-02-01", "C", 1, 1, None, "Pulley", True),
        (2, 2, "2024-02-01", "C", 1, 1, None, "Pulley", True),
        (3, 3, "2024-02-01", "C", 1, 1, None, "Pulley", True),
        (4, 4, "2024-02-01", last_status, 1, 1, None, "Pulley", True),
    ]
    assert answer(52, 1, (orders, details)) == gap


def test_spindle_week_ends_on_sunday_even_across_years_and_ties_do_not_count() -> None:
    orders = [(1, "2024-12-30", 100, "Orchard"), (2, "2024-12-30", 100, "Heath")]
    details = [
        (1, 1, "2024-12-30", "A", 6, 1, None, "Spindle", True),
        (2, 2, "2025-01-03", "C", 4, 1, None, "Spindle", True),
        (3, 1, "2025-01-04", "C", 5, 1, None, "Spindle", True),
        (4, 2, "2025-01-05", "C", 5, 1, None, "Spindle", True),
        (5, 2, "2025-01-05", "C", 2, 1, None, "Piston", True),
        (6, 1, "2025-01-06", "A", 6, 1, None, "Spindle", True),
        (7, 2, "2025-01-12", "P", 7, 1, None, "Spindle", True),
        (8, 2, "2025-01-18", "A", 1, 1, None, "Spindle", True),
    ]
    assert answer(52, 2, (orders, details)) == 2


def test_piston_qualifies_order_but_net_completed_charges_span_all_workshops() -> None:
    orders = [
        (1, "2024-02-01", 20, "Basin"),
        (2, "2024-02-01", 30, "Iron Valley"),
        (3, "2024-02-01", 50, "Heath"),
        (4, "2024-02-01", -4, "Orchard"),
    ]
    details = [
        (1, 1, "2024-02-01", "C", 1, 7, None, "Piston", True),
        (2, 1, "2024-02-01", "C", 1, 8, None, "Piston", True),
        (3, 1, "2024-02-01", "C", 1, 17, None, "Pulley", True),
        (4, 1, "2024-02-01", "C", 1, -2, None, "Spindle", True),
        (5, 1, "2024-02-01", "P", 1, 5, None, "Piston", True),
        (6, 2, "2024-02-01", "C", 1, 4, None, "Piston", True),
        (7, 3, "2024-02-01", "A", 1, 1, None, "Piston", True),
        (8, 3, "2024-02-01", "C", 1, 88, None, "Spindle", True),
        (9, 4, "2024-02-01", "C", 1, -1, None, "Piston", True),
    ]
    # Order 1 exceeds its authorisation by 10 cents, order 4 by 3.
    assert answer(52, 3, (orders, details)) == 13


def test_negative_limit_includes_missing_note_and_excludes_exact_hold() -> None:
    details = [
        (1, 1, "2024-01-01", "L", 3, -100, None, "Dune", False),
        (2, 1, "2024-01-01", "L", 3, -200, "HOLD ", "Estuary", False),
        (3, 1, "2024-01-01", "V", 3, -99, None, "Dune", False),
        (4, 1, "2024-01-01", "E", 3, -101, "HOLD", "Estuary", True),
        (5, 2, "2024-01-01", "L", 3, -100, None, "Ridge", False),
        (6, 2, "2024-01-01", "L", 3, 100, None, "Estuary", False),
    ]
    assert answer(53, 0, (details,)) == 2


def test_fault_checks_count_across_networks_even_with_zero_passes_but_exclude_ties() -> None:
    details = [
        (1, 1, "2024-01-01", "L", 1, 1, None, "Ridge", False),
        (2, 1, "2024-01-02", "E", 1, 1, None, "Dune", False),
        (3, 1, "2024-01-03", "V", 9, 1, None, "Dune", False),
        (4, 2, "2024-01-01", "E", 1, 1, None, "Dune", False),
        (5, 3, "2024-01-01", "L", 1, 1, None, "Dune", False),
        (6, 3, "2024-01-01", "V", 1, 1, None, "Dune", False),
        (7, 4, "2024-01-01", "W", 1, 1, None, "Dune", False),
    ]
    assert answer(53, 1, (details,)) == 2


def test_drift_or_leak_counts_unique_weekend_station_days() -> None:
    details = [
        (1, 1, "2024-01-05", "D", 1, 1, None, "Dune", False),
        (2, 1, "2024-01-06", "D", 1, 1, None, "Dune", False),
        (3, 1, "2024-01-06", "W", 1, 1, None, "Marsh", False),
        (4, 2, "2024-01-06", "W", 1, 1, None, "Dune", False),
        (5, 1, "2024-01-07", "D", 1, 1, None, "Dune", False),
        (6, 1, "2024-01-08", "W", 1, 1, None, "Dune", False),
        (7, 3, "2024-01-07", "L", 1, 1, None, "Dune", False),
    ]
    assert answer(53, 2, (details,)) == 3


def test_monthly_excess_nets_signed_cents_per_station_before_applying_threshold() -> None:
    details = [
        (1, 1, "2024-01-01", "V", 1, -450, None, "Dune", False),
        (2, 1, "2024-01-31", "L", 1, -310, None, "Estuary", False),
        (3, 1, "2024-01-30", "D", 1, 100, None, "Dune", False),
        (4, 1, "2024-01-01", "E", 1, -800, "HOLD", "Dune", True),
        (5, 2, "2024-01-01", "D", 1, -500, None, "Marsh", False),
        (6, 1, "2024-02-01", "W", 1, 800, None, "Dune", False),
        (7, 1, "2025-01-01", "E", 1, -530, None, "Dune", False),
    ]
    # Station 1 exceeds the threshold by 160 cents in January 2024 and 30 in January 2025.
    assert answer(53, 3, (details,)) == 190


@pytest.mark.parametrize("domain", [51, 52, 53])
@pytest.mark.parametrize("index", range(4))
def test_empty_visible_population_returns_integer_zero(domain: int, index: int) -> None:
    result = answer(domain, index, ([], []) if domain == 52 else ([],))
    assert type(result) is int
    assert result == 0
