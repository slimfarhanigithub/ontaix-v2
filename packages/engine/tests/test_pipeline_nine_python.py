"""Tests of the plain Python reference answers on small invented rows."""

import pytest

from trial.pipeline_nine_python import answer


def _load(i, washer, day, code, cents, place="Alder", note=None):
    return (i, washer, day, code, 1, cents, note, place, note is None or note.strip(" \t") == "")


def _trip(i, job, day, code, boxes, cents=0, depot="Quarry", note=None):
    held = note is not None and "HOLD" in note.split("\n")
    return (i, job, day, code, boxes, cents, note, depot, held)


def _alt(i, garment, day, code, cents, place="Linnet", note=None):
    return (i, garment, day, code, 1, cents, note, place, note is None)


def _both_orders(domain, index, visible):
    forwards = answer(domain, index, visible)
    backwards = answer(domain, index, tuple(list(reversed(rows)) for rows in visible))
    assert forwards == backwards
    assert type(forwards) is int
    return forwards


def test_laundry_excess_counts_only_part_above_threshold():
    rows = [
        _load(1, 1, "2024-01-01", "W", 4500),
        _load(2, 1, "2024-01-01", "W", 4000),
        _load(3, 2, "2024-01-01", "W", 5000, "Briar"),
        _load(4, 2, "2024-01-01", "W", 9000, "Cobble"),
        _load(5, 2, "2024-01-01", "P", 9000),
        _load(6, 2, "2024-01-01", "W", -9000),
    ]
    assert _both_orders(57, 0, (rows,)) == 1500


def test_laundry_dominant_load_removes_one_copy_of_the_maximum():
    rows = [
        _load(1, 1, "2024-01-01", "W", 100),
        _load(2, 1, "2024-01-01", "W", 100),
        _load(3, 2, "2024-01-01", "W", 100),
        _load(4, 2, "2024-01-01", "D", -50, "Dunmore"),
        _load(5, 3, "2024-01-01", "W", 0),
        _load(6, 4, "2024-01-01", "W", 7),
    ]
    assert _both_orders(57, 1, (rows,)) == 2


def test_laundry_early_month_pairs_by_year_and_month():
    rows = [
        _load(1, 1, "2024-01-15", "W", 1),
        _load(2, 1, "2024-01-01", "P", 1),
        _load(3, 1, "2025-01-03", "W", 1),
        _load(4, 1, "2024-02-16", "W", 1),
        _load(5, 2, "2024-02-29", "W", 1),
        _load(6, 2, "2024-03-02", "S", 1),
    ]
    assert _both_orders(57, 2, (rows,)) == 2


def test_laundry_rewashes_strictly_after_first_damage():
    rows = [
        _load(1, 1, "2024-01-05", "D", 1),
        _load(2, 1, "2024-01-03", "D", 1),
        _load(3, 1, "2024-01-03", "R", 1),
        _load(4, 1, "2024-01-04", "R", 1),
        _load(5, 1, "2024-02-01", "R", 1, "Cobble"),
        _load(6, 2, "2024-02-01", "R", 1),
    ]
    assert _both_orders(57, 3, (rows,)) == 2


def test_removal_cost_per_box_floors_toward_lower_number():
    trips = [
        _trip(1, 1, "2024-01-01", "U", 3, -10),
        _trip(2, 1, "2024-01-01", "U", 41, 1000),
        _trip(3, 1, "2024-01-01", "U", 0, 1000),
        _trip(4, 1, "2024-01-01", "U", 3, 1000, "Moss"),
    ]
    assert _both_orders(58, 0, ([], trips)) == -4
    assert answer(58, 0, ([], [])) == 0


def test_removal_same_rank_regions_breaks_ties_by_name():
    jobs = [(1, "2024-01-01", 500, "Westcliff"), (2, "2024-01-01", 500, "Eastgate")]
    trips = [_trip(1, 1, "2024-01-01", "L", 5), _trip(2, 2, "2024-01-01", "L", 3)]
    # Quotes: Eastgate, Westcliff, Millbrook, Southfield. Boxes: Westcliff, Eastgate, Millbrook, Southfield.
    assert _both_orders(58, 1, (jobs, trips)) == 2


def test_removal_monthly_rises_fill_empty_months_with_zero():
    trips = [
        _trip(1, 1, "2024-11-10", "U", 5),
        _trip(2, 1, "2025-01-10", "U", 2),
        _trip(3, 1, "2025-02-10", "U", 2),
        _trip(4, 1, "2025-03-10", "L", 9),
    ]
    assert _both_orders(58, 2, ([], trips)) == 1


def test_removal_top_job_boxes_skip_held_trips():
    jobs = [(job, "2024-01-01", 100, "Eastgate") for job in range(1, 12)]
    jobs.append((12, "2024-01-01", 200, "Millbrook"))
    trips = [
        _trip(1, 12, "2024-01-01", "L", 4),
        _trip(2, 12, "2024-01-01", "L", 6, note="x\nHOLD"),
        _trip(3, 9, "2024-01-01", "L", -1, note="HOLD later"),
        _trip(4, 10, "2024-01-01", "L", 50),
    ]
    assert _both_orders(58, 3, (jobs, trips)) == 3


def test_alteration_sewn_totals_within_bounds():
    rows = [
        _alt(1, 1, "2024-01-01", "W", 5000),
        _alt(2, 2, "2024-01-01", "W", 25000),
        _alt(3, 2, "2024-01-01", "W", -5000, "Wren"),
        _alt(4, 3, "2024-01-01", "W", 4999),
        _alt(5, 4, "2024-01-01", "C", 9000),
    ]
    assert _both_orders(59, 0, (rows,)) == 2


def test_alteration_fitted_lead_and_tie():
    rows = [
        _alt(1, 1, "2024-01-01", "F", 1),
        _alt(2, 1, "2024-01-02", "F", 1),
        _alt(3, 2, "2024-01-01", "F", 1),
        _alt(4, 3, "2024-01-01", "F", 1),
        _alt(5, 1, "2024-01-01", "F", 1, "Wren"),
    ]
    assert _both_orders(59, 1, (rows,)) == 2
    rows.append(_alt(6, 4, "2024-01-01", "F", 1, "Wren"))
    rows.append(_alt(7, 5, "2024-01-01", "F", 1, "Wren"))
    assert _both_orders(59, 1, (rows,)) == 0


def test_alteration_full_months():
    places = ["Linnet", "Wren", "Plover", "Siskin", "Finch"]
    rows = [_alt(i, i, "2024-02-0" + str(i + 1), "M", 1, place) for i, place in enumerate(places)]
    rows += [_alt(10 + i, i, "2025-02-01", "M", 1, place) for i, place in enumerate(places[:4])]
    assert _both_orders(59, 2, (rows,)) == 1


def test_alteration_unnoted_fee_of_shared_garments():
    rows = [
        _alt(1, 1, "2024-01-01", "M", 100),
        _alt(2, 1, "2024-01-01", "C", -30, "Wren"),
        _alt(3, 1, "2024-01-01", "C", 999, "Wren", note=" "),
        _alt(4, 2, "2024-01-01", "C", 500),
        _alt(5, 2, "2024-01-01", "C", 500),
    ]
    assert _both_orders(59, 3, (rows,)) == 70


def test_unknown_question_raises():
    with pytest.raises(ValueError):
        answer(57, 4, ([],))
    with pytest.raises(ValueError):
        answer(60, 0, ([],))
