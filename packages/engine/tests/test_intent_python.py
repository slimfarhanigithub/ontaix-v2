"""Hand-calculated examples for the Python intent reference."""

import pytest

from trial.intent_python import answer


@pytest.mark.parametrize("domain", (51, 52, 53))
@pytest.mark.parametrize("index", range(4))
def test_empty_tables(domain: int, index: int) -> None:
    assert answer(domain, index, ([], []) if domain == 52 else ([],)) == 0


@pytest.mark.parametrize("domain,index", [(50, 0), (51, -1), (51, 4), (52, 4), (53, 4)])
def test_unavailable_question(domain: int, index: int) -> None:
    with pytest.raises(ValueError):
        answer(domain, index, ())


def test_tint_cost_includes_signed_boundaries_and_excludes_hold_lines() -> None:
    rows = [
        (7, 1, "2024-01-01", "T", -50, -20, None, "Amber", False),
        (6, 1, "2024-01-01", "T", 1, 9, "HOLD ", "Amber", False),
        (5, 1, "2024-01-01", "T", 50, 12, "ok\nHOLD\nok", "Amber", True),
        (4, 1, "2024-01-01", "T", 0, 25, None, "Amber", False),
        (3, 1, "2024-01-01", "T", 51, 25, None, "Amber", False),
        (2, 1, "2024-01-01", "X", 50, 25, None, "Amber", False),
        (1, 1, "2024-01-01", "T", 1, 25, None, "Flax", False),
    ]
    assert answer(51, 0, (rows,)) == -11


def test_fixed_cost_comparison_requires_both_houses_and_excludes_ties() -> None:
    rows = [
        (1, 1, "2024-01-01", "X", 1, -6, None, "Lichen", False),
        (2, 1, "2024-01-02", "X", 1, -7, None, "Madder", False),
        (3, 1, "2024-01-03", "X", 1, 2, None, "Madder", False),
        (4, 2, "2024-01-01", "X", 1, 8, None, "Madder", False),
        (5, 2, "2024-01-01", "T", 1, 3, None, "Lichen", False),
        (6, 3, "2024-01-01", "X", 1, 2, None, "Lichen", False),
        (7, 3, "2024-01-01", "X", 1, 2, None, "Madder", False),
    ]
    assert answer(51, 1, (rows,)) == 1


def test_flax_turnaround_requires_adjacent_days_and_counts_a_batch_once() -> None:
    rows = [
        (1, 1, "2024-03-01", "R", 1, 0, None, "Flax", False),
        (2, 1, "2024-02-29", "T", 1, 0, None, "Flax", False),
        (3, 1, "2023-12-31", "T", 1, 0, None, "Flax", False),
        (4, 1, "2024-01-01", "R", 1, 0, None, "Flax", False),
        (5, 2, "2024-02-28", "T", 1, 0, None, "Flax", False),
        (6, 2, "2024-03-01", "R", 1, 0, None, "Flax", False),
        (7, 3, "2024-02-01", "T", 1, 0, None, "Flax", False),
        (8, 3, "2024-02-02", "R", 1, 0, None, "Flax", False),
        (9, 3, "2024-02-29", "T", 1, 0, None, "Amber", False),
        (10, 3, "2024-03-01", "R", 1, 0, None, "Flax", False),
    ]
    assert answer(51, 2, (rows,)) == 1


def test_reserve_uses_first_hold_and_next_fix_across_houses() -> None:
    rows = [
        (1, 1, "2024-02-10", "X", 1, 50, None, "Madder", False),
        (2, 1, "2024-02-05", "T", 1, 12, "HOLD", "Amber", True),
        (3, 1, "2024-02-06", "X", 1, -7, None, "Amber", False),
        (4, 1, "2024-02-06", "B", 1, -90, None, "Flax", False),
        (5, 1, "2024-02-04", "R", 1, 6, None, "Amber", False),
        (6, 1, "2024-02-03", "X", 1, 40, "HOLD", "Madder", True),
        (7, 2, "2024-02-03", "T", 1, 70, "HOLD", "Amber", True),
        (8, 2, "2024-02-04", "R", 1, 8, None, "Amber", False),
        (9, 3, "2024-02-05", "X", 1, 9, None, "Flax", False),
    ]
    assert answer(51, 3, (rows,)) == 11


def test_invoice_uses_authorisation_region_and_verified_blank_flag() -> None:
    orders = [
        (1, "2024-01-01", 25_000, "Iron Valley"),
        (2, "2024-01-01", 24_999, "Iron Valley"),
        (3, "2024-01-01", 30_000, "Basin"),
    ]
    rows = [
        (1, 1, "2024-01-01", "C", 1, 12, " \t", "Spindle", True),
        (2, 1, "2024-01-01", "C", 1, -3, None, "Spindle", True),
        (3, 1, "2024-01-01", "C", 1, 8, "\n", "Spindle", False),
        (4, 1, "2024-01-01", "A", 1, 8, "", "Spindle", True),
        (5, 1, "2024-01-01", "C", 1, 8, "", "Pulley", True),
        (6, 2, "2024-01-01", "C", 1, 8, "", "Spindle", True),
        (7, 3, "2024-01-01", "C", 1, 8, "", "Spindle", True),
    ]
    assert answer(52, 0, (orders, rows)) == 9


def test_labour_and_cost_must_both_compare_strictly_on_completed_rows() -> None:
    orders = [(i, "2024-01-01", 0, "Basin") for i in range(1, 5)]
    rows = [
        (1, 1, "2024-01-01", "C", 9, 6, None, "Spindle", True),
        (2, 1, "2024-01-02", "C", -2, -3, None, "Spindle", True),
        (3, 1, "2024-01-02", "C", 6, 4, None, "Pulley", True),
        (4, 2, "2024-01-01", "C", 7, 4, None, "Spindle", True),
        (5, 2, "2024-01-02", "C", 6, 4, None, "Pulley", True),
        (6, 3, "2024-01-01", "C", 6, 3, None, "Spindle", True),
        (7, 3, "2024-01-02", "C", 6, 4, None, "Pulley", True),
        (8, 4, "2024-01-01", "C", 6, -1, None, "Spindle", True),
        (9, 4, "2024-01-02", "A", 1, 2, None, "Pulley", True),
    ]
    assert answer(52, 1, (orders, rows)) == 1


def test_fortnight_uses_openings_even_without_operations_and_first_start() -> None:
    orders = [
        (1, "2024-02-29", 0, "Basin"),
        (2, "2024-02-16", 0, "Basin"),
        (3, "2024-03-01", 0, "Basin"),
        (4, "2024-02-20", 0, "Basin"),
    ]
    rows = [
        (1, 1, "2024-03-01", "A", 1, 0, None, "Pulley", True),
        (2, 1, "2024-03-01", "A", 1, 0, None, "Spindle", True),
        (3, 3, "2024-03-02", "A", 1, 0, None, "Pulley", True),
        (4, 4, "2024-02-21", "A", 1, 0, None, "Pulley", True),
        (5, 4, "2024-02-20", "A", 1, 0, None, "Spindle", True),
    ]
    assert answer(52, 2, (orders, rows)) == 1


def test_top_up_nets_each_region_including_orders_without_completions() -> None:
    orders = [
        (1, "2024-01-01", 10, "Basin"),
        (2, "2024-01-01", 5, "Basin"),
        (3, "2024-01-01", 50, "Heath"),
        (4, "2024-01-01", -2, "Orchard"),
    ]
    rows = [
        (1, 1, "2024-01-01", "C", 1, 23, None, "Spindle", True),
        (2, 1, "2024-01-02", "C", 1, -4, None, "Pulley", True),
        (3, 2, "2024-01-01", "P", 1, 40, None, "Pulley", True),
    ]
    assert answer(52, 3, (orders, rows)) == 6


def test_gross_passed_adjustments_include_both_signs_at_threshold() -> None:
    rows = [
        (1, 1, "2024-01-01", "V", 1, 50, None, "Dune", False),
        (2, 1, "2024-01-01", "V", 1, -50, None, "Prairie", False),
        (3, 1, "2024-01-01", "V", 1, -49, None, "Prairie", False),
        (4, 1, "2024-01-01", "V", 1, 80, None, "Marsh", False),
        (5, 1, "2024-01-01", "E", 1, 70, None, "Dune", False),
    ]
    assert answer(53, 0, (rows,)) == 100


def test_workload_counts_checks_above_each_stations_unrounded_daily_mean() -> None:
    rows = [
        (1, 1, "2024-01-01", "D", 1, 9, None, "Dune", False),
        (2, 1, "2024-01-01", "L", 1, 8, None, "Ridge", False),
        (3, 1, "2024-01-03", "D", 1, 7, None, "Dune", False),
        (4, 1, "2024-01-05", "D", 1, -2, None, "Ridge", False),
        (5, 1, "2024-01-05", "L", 1, 5, None, "Marsh", False),
        (6, 2, "2024-01-01", "D", 1, 7, None, "Dune", False),
        (7, 2, "2024-01-01", "E", 1, 8, None, "Dune", False),
        (8, 2, "2024-01-01", "V", 1, 0, None, "Dune", False),
    ]
    # Station 1 has counts 2, 1, 2 (mean 5/3). Station 2 has one active day.
    assert answer(53, 1, (rows,)) == 4


def test_power_faults_need_both_day_types_in_one_year_and_month() -> None:
    rows = [
        (1, 1, "2024-01-05", "E", 1, 0, None, "Dune", False),
        (2, 2, "2024-01-06", "E", 1, 0, None, "Dune", False),
        (3, 1, "2024-02-05", "E", 1, 0, None, "Dune", False),
        (4, 1, "2023-02-05", "E", 1, 0, None, "Dune", False),
        (5, 1, "2024-02-04", "E", 1, 0, None, "Marsh", False),
        (6, 1, "2024-02-04", "L", 1, 0, None, "Dune", False),
    ]
    assert answer(53, 2, (rows,)) == 1


def test_weather_reserve_uses_one_daily_peak_per_station_after_netting() -> None:
    rows = [
        (1, 1, "2024-01-01", "D", 1, 200, None, "Dune", False),
        (2, 1, "2024-01-01", "E", 1, -80, None, "Ridge", False),
        (3, 1, "2024-01-02", "L", 1, 110, None, "Dune", False),
        (4, 2, "2024-01-01", "V", 1, 70, None, "Marsh", False),
        (5, 2, "2024-01-01", "W", 1, 45, None, "Dune", False),
        (6, 3, "2024-01-01", "D", 1, 100, None, "Dune", False),
    ]
    assert answer(53, 3, (rows,)) == 35
