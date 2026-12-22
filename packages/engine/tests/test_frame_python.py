"""Hand-calculated examples for the original T-001 frame question indices."""

import pytest

from trial.frame_python import answer


@pytest.mark.parametrize(("domain", "index"), [(51, 4), (52, -1), (53, 4), (54, 0), (51, True)])
def test_unknown_questions_are_rejected(domain: int, index: int) -> None:
    with pytest.raises(ValueError):
        answer(domain, index, ([],))


@pytest.mark.parametrize("domain", [51, 52, 53])
@pytest.mark.parametrize("index", range(4))
def test_no_visible_rows(domain: int, index: int) -> None:
    assert answer(domain, index, ([], []) if domain == 52 else ([],)) == 0


def test_fabric_metres_use_the_line_marker_and_signed_quantity() -> None:
    rows = [
        (1, 1, "2024-01-01", "T", 10, 0, "x\nHOLD", "Madder", True),
        (2, 1, "2024-01-01", "X", -3, 0, None, "Lichen", False),
        (3, 1, "2024-01-01", "T", 4, 0, "HOLD ", "Madder", False),
        (4, 2, "2024-01-01", "X", 9, 0, "HOLD", "Lichen", True),
        (5, 2, "2024-01-01", "T", 5, 0, "HOLD", "Amber", True),
    ]
    assert answer(51, 0, (rows,)) == 7


def test_compare_total_cost_only_for_batches_with_both_treatments() -> None:
    rows = [
        (1, 1, "2024-01-01", "T", 1, 0, None, "Lichen", False),
        (2, 1, "2024-01-01", "X", 1, -3, None, "Amber", False),
        (3, 2, "2024-01-01", "T", 1, 8, None, "Amber", False),
        (4, 2, "2024-01-01", "T", 1, -2, None, "Amber", False),
        (5, 2, "2024-01-01", "X", 1, 6, None, "Amber", False),
        (6, 3, "2024-01-01", "T", 1, 5, None, "Amber", False),
        (7, 4, "2024-01-01", "X", 1, -5, None, "Amber", False),
    ]
    assert answer(51, 1, (rows,)) == 1


def test_next_day_counts_dates_once_even_across_batches() -> None:
    rows = [
        (1, 1, "2024-02-28", "S", 1, 0, None, "Amber", False),
        (2, 2, "2024-02-28", "S", 1, 0, None, "Amber", False),
        (3, 3, "2024-02-29", "R", 1, 0, None, "Flax", False),
        (4, 2, "2024-02-26", "S", 1, 0, None, "Amber", False),
        (5, 3, "2024-02-27", "R", 1, 0, None, "Amber", False),
    ]
    assert answer(51, 2, (rows,)) == 1


def test_rinse_cost_in_open_interval_uses_first_fix_after_first_hold() -> None:
    rows = [
        (1, 1, "2024-01-07", "X", 1, 0, None, "Amber", False),
        (2, 1, "2024-01-01", "X", 1, 0, None, "Amber", False),
        (3, 1, "2024-01-02", "X", 1, 0, "HOLD", "Amber", True),
        (4, 1, "2024-01-02", "R", 1, 6, None, "Amber", False),
        (5, 1, "2024-01-03", "R", 1, -8, "HOLD", "Flax", True),
        (6, 1, "2024-01-03", "R", 1, 3, None, "Madder", False),
        (7, 1, "2024-01-04", "R", 1, 7, None, "Amber", False),
        (8, 1, "2024-01-04", "X", 1, 0, None, "Amber", False),
        (9, 2, "2024-01-02", "T", 1, 0, "HOLD", "Amber", True),
        (10, 2, "2024-01-03", "R", 1, 9, None, "Amber", False),
    ]
    assert answer(51, 3, (rows,)) == -5


def test_count_each_order_once_across_both_documentation_conditions() -> None:
    orders = [(key, "2024-01-01", 0, "Heath") for key in range(1, 6)]
    rows = [
        (1, 1, "2024-01-01", "P", 1, 0, " \t", "Spindle", True),
        (2, 1, "2024-01-01", "C", 1, 0, "ok", "Piston", False),
        (3, 2, "2024-01-01", "C", 1, 0, "\n", "Piston", False),
        (4, 3, "2024-01-01", "P", 1, 0, "ok", "Spindle", False),
        (5, 4, "2024-01-01", "C", 1, 0, None, "Piston", True),
        (6, 5, "2024-01-01", "P", 1, 0, None, "Spindle", True),
    ]
    assert answer(52, 0, (orders, rows)) == 3


def test_workshops_compare_distinct_orders_with_overlap() -> None:
    orders = [(key, "2024-01-01", 0, "Heath") for key in (1, 2)]
    rows = [
        (1, 1, "2024-01-01", "A", 1, 0, None, "Spindle", True),
        (2, 1, "2024-01-01", "A", 1, 0, None, "Spindle", True),
        (3, 1, "2024-01-01", "K", 1, 0, None, "Spindle", True),
        (4, 1, "2024-01-01", "A", 1, 0, None, "Pulley", True),
        (5, 2, "2024-01-01", "A", 1, 0, None, "Piston", True),
        (6, 1, "2024-01-01", "A", 1, 0, None, "Piston", True),
        (7, 1, "2024-01-01", "K", 1, 0, None, "Piston", True),
    ]
    assert answer(52, 1, (orders, rows)) == 2


def test_first_completion_must_be_zero_to_six_days_after_request() -> None:
    orders = [(key, "2024-02-25", 0, "Heath") for key in range(1, 6)]
    rows = [
        (1, 1, "2024-02-25", "C", 1, 0, None, "Spindle", True),
        (2, 2, "2024-03-03", "C", 1, 0, None, "Spindle", True),
        (3, 2, "2024-03-02", "C", 1, 0, None, "Spindle", True),
        (4, 3, "2024-02-25", "A", 1, 0, None, "Spindle", True),
        (5, 3, "2024-03-03", "C", 1, 0, None, "Piston", True),
        (6, 4, "2024-02-26", "C", 1, 0, None, "Piston", True),
        (7, 4, "2024-02-24", "C", 1, 0, None, "Piston", True),
    ]
    assert answer(52, 2, (orders, rows)) == 2


def test_positive_regional_overruns_include_ties_and_orders_without_details() -> None:
    orders = [
        (1, "2024-01-01", 100, "Basin"),
        (2, "2024-01-01", -2, "Basin"),
        (3, "2024-01-01", 0, "Heath"),
        (4, "2024-01-01", -9, "Heath"),
        (5, "2024-01-01", 50, "Orchard"),
        (6, "2024-01-01", 10, "Iron Valley"),
    ]
    rows = [
        (1, 1, "2024-01-01", "A", 3, 110, None, "Spindle", True),
        (2, 1, "2024-01-01", "C", -1, -5, None, "Piston", True),
        (3, 2, "2024-01-01", "Q", 4, 3, None, "Pulley", True),
        (4, 3, "2024-01-01", "C", 32, 8, None, "Piston", True),
        (5, 5, "2024-01-01", "C", 16, 50, None, "Piston", True),
        (6, 6, "2024-01-01", "C", 8, 11, None, "Piston", True),
    ]
    # Basin's orders tie at +5. Order 4 wins Heath with zero minutes.
    assert answer(52, 3, (orders, rows)) == 14


def test_weather_counts_checks_with_exact_marker_or_other_including_null() -> None:
    rows = [
        (1, 1, "2024-01-01", "D", 1, 0, "HOLD", "Ridge", True),
        (2, 1, "2024-01-01", "D", 1, 0, "HOLD", "Ridge", True),
        (3, 1, "2024-01-01", "D", 1, 0, "HOLD\n", "Ridge", False),
        (4, 2, "2024-01-01", "L", 1, 0, None, "Marsh", False),
        (5, 2, "2024-01-01", "L", 1, 0, "HOLD", "Marsh", True),
    ]
    assert answer(53, 0, (rows,)) == 3


def test_network_spread_uses_zero_only_for_missing_networks() -> None:
    rows = [
        (1, 1, "2024-01-01", "D", 9, 0, None, "Ridge", False),
        (2, 1, "2024-01-01", "L", -2, 0, None, "Ridge", False),
        (3, 2, "2024-01-01", "V", 4, 0, None, "Marsh", False),
        (4, 3, "2024-01-01", "V", 2, 0, None, "Prairie", False),
        (5, 3, "2024-01-01", "V", 4, 0, None, "Dune", False),
        (6, 3, "2024-01-01", "V", 6, 0, None, "Estuary", False),
    ]
    assert answer(53, 1, (rows[:-1],)) == 7
    assert answer(53, 1, (rows,)) == 5


def test_weekly_distinct_leaking_stations_across_new_year_and_sunday() -> None:
    rows = [
        (1, 1, "2024-12-30", "W", 1, 0, None, "Ridge", False),
        (2, 1, "2024-12-31", "W", 1, 0, None, "Marsh", False),
        (3, 2, "2025-01-05", "W", 1, 0, None, "Dune", False),
        (4, 3, "2025-01-06", "W", 1, 0, None, "Ridge", False),
        (5, 4, "2024-01-01", "W", 1, 0, None, "Ridge", False),
        (6, 5, "2025-01-01", "L", 1, 0, None, "Ridge", False),
        (7, 6, "2024-12-31", "W", 1, 0, None, "Dune", False),
    ]
    assert answer(53, 2, (rows,)) == 3


def test_station_minima_use_two_distinct_days_with_every_check_eligible() -> None:
    rows = [
        (1, 1, "2024-01-01", "V", 3, 0, None, "Ridge", False),
        (2, 1, "2024-01-01", "V", 5, 0, None, "Marsh", False),
        (3, 1, "2024-01-02", "V", 9, 0, None, "Ridge", False),
        (4, 1, "2024-01-03", "V", 1, 0, None, "Ridge", False),
        (5, 1, "2024-01-03", "D", 1, 0, None, "Ridge", False),
        (6, 1, "2024-01-04", "V", 2, 0, None, "Ridge", False),
        (7, 1, "2024-01-04", "V", 1, 0, "HOLD", "Ridge", True),
        (8, 2, "2024-01-01", "V", -2, 0, "HOLD ", "Dune", False),
        (9, 2, "2024-01-02", "V", 2, 0, None, "Dune", False),
        (10, 3, "2024-01-01", "V", 3, 0, None, "Marsh", False),
        (11, 3, "2024-01-01", "V", 4, 0, None, "Marsh", False),
    ]
    assert answer(53, 3, (rows,)) == 6
