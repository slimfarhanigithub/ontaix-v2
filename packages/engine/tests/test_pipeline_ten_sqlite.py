"""Tests of the SQLite reference of the sixth multistage study, on small invented rows."""

import pytest

from trial.pipeline_ten_sqlite import answer


def _bake(i, oven, day, code, qty, cents, note=None, place="Barley"):
    return (i, oven, day, code, qty, cents, note, place, note == "HOLD")


def _visit(i, stay, day, code, minutes, cents, kennel, note="x"):
    return (i, stay, day, code, minutes, cents, note, kennel, False)


def _round(i, building, day, code, panes, cents, place="Tannery", flagged=False):
    return (i, building, day, code, panes, cents, None, place, flagged)


def _check(domain, index, visible, expected):
    assert answer(domain, index, visible) == expected
    reversed_visible = tuple(list(reversed(rows)) for rows in visible)
    assert answer(domain, index, reversed_visible) == expected


def test_60_0_floors_each_bake_toward_negative_infinity():
    rows = [
        _bake(1, 1, "2024-01-01", "U", 10, 1299),
        _bake(2, 1, "2024-01-01", "U", 12, -150, place="Millet"),
        _bake(3, 1, "2024-01-01", "U", 11, -100),
        _bake(4, 1, "2024-01-01", "U", 9, 5000),
        _bake(5, 1, "2024-01-01", "B", 20, 5000),
        _bake(6, 1, "2024-01-01", "U", 20, 5000, place="Spelt"),
    ]
    _check(60, 0, (rows,), 12 - 2 - 1)


def test_60_1_counts_ovens_with_millet_minimum_above_spelt_maximum():
    rows = [
        _bake(1, 1, "2024-01-01", "B", 5, 0, place="Millet"),
        _bake(2, 1, "2024-01-02", "D", -3, 0, place="Spelt"),
        _bake(3, 2, "2024-01-01", "B", 4, 0, place="Millet"),
        _bake(4, 2, "2024-01-01", "B", 4, 0, place="Spelt"),
        _bake(5, 3, "2024-01-01", "B", 9, 0, place="Millet"),
    ]
    _check(60, 1, (rows,), 1)


def test_60_2_counts_discarded_after_scorched_within_three_days():
    rows = [
        _bake(1, 1, "2024-02-28", "S", 1, 0),
        _bake(2, 1, "2024-03-02", "D", 1, 0, place="Emmer"),
        _bake(3, 1, "2024-03-03", "D", 1, 0),
        _bake(4, 2, "2024-03-01", "S", 1, 0),
        _bake(5, 2, "2024-03-01", "D", 1, 0),
        _bake(6, 2, "2024-02-25", "S", 1, 0),
    ]
    _check(60, 2, (rows,), 1)


def test_60_3_sums_underbaked_loaves_on_barley_scorched_days():
    rows = [
        _bake(1, 1, "2024-01-01", "S", 1, 0),
        _bake(2, 1, "2024-01-01", "S", 1, 0),
        _bake(3, 2, "2024-01-01", "U", 7, 0, place="Spelt"),
        _bake(4, 2, "2024-01-01", "U", -2, 0, place="Emmer"),
        _bake(5, 2, "2024-01-01", "U", 100, 0),
        _bake(6, 2, "2024-01-02", "U", 100, 0, place="Spelt"),
    ]
    _check(60, 3, (rows,), 5)


def test_61_0_sums_charges_of_at_least_a_quarter_of_prepaid():
    parents = [(1, "2024-01-01", 400, "Redhill"), (2, "2024-01-01", -10, "Ashgrove")]
    visits = [
        _visit(1, 1, "2024-01-02", "W", 1, 100, "Birch"),
        _visit(2, 1, "2024-01-02", "G", 1, 99, "Hazel"),
        _visit(3, 2, "2024-01-02", "W", 1, -2, "Hazel"),
        _visit(4, 1, "2024-01-02", "W", 1, 500, "Rowan"),
        _visit(5, 1, "2024-01-02", "F", 1, 500, "Birch"),
    ]
    _check(61, 0, (parents, visits), 98)


def test_61_1_sums_suburb_maxima_with_empty_cells_at_zero():
    parents = [(1, "2024-01-01", 0, "Redhill"), (2, "2024-01-01", 0, "Ashgrove")]
    visits = [
        _visit(1, 1, "2024-01-02", "W", 30, 0, "Birch"),
        _visit(2, 1, "2024-01-02", "W", 50, 0, "Hazel"),
        _visit(3, 2, "2024-01-02", "W", -5, 0, "Hazel"),
        _visit(4, 2, "2024-01-02", "F", 90, 0, "Rowan"),
    ]
    _check(61, 1, (parents, visits), 50)


def test_61_2_counts_stays_over_three_calendar_months():
    parents = [(1, "2024-01-01", 0, "Redhill"), (2, "2024-01-01", 0, "Redhill")]
    visits = [
        _visit(1, 1, "2023-12-31", "F", 0, 0, "Birch"),
        _visit(2, 1, "2024-01-01", "F", 0, 0, "Birch"),
        _visit(3, 1, "2024-12-01", "F", 0, 0, "Birch"),
        _visit(4, 2, "2024-01-01", "F", 0, 0, "Birch"),
        _visit(5, 2, "2025-01-01", "F", 0, 0, "Birch"),
    ]
    _check(61, 2, (parents, visits), 1)


def test_61_3_counts_rowan_first_stays_with_another_kennel():
    parents = [(s, "2024-01-01", 0, "Redhill") for s in (1, 2, 3)]
    visits = [
        _visit(1, 1, "2024-01-02", "F", 0, 0, "Rowan"),
        _visit(2, 1, "2024-01-02", "F", 0, 0, "Birch"),
        _visit(3, 2, "2024-01-02", "F", 0, 0, "Hazel"),
        _visit(4, 2, "2024-01-01", "F", 0, 0, "Rowan"),
        _visit(5, 3, "2024-01-01", "F", 0, 0, "Rowan"),
        _visit(6, 3, "2024-01-03", "F", 0, 0, "Rowan"),
    ]
    _check(61, 3, (parents, visits), 2)


def test_62_0_caps_unflagged_cleaned_panes_at_sixty():
    rows = [
        _round(1, 1, "2024-01-01", "C", 61, 0),
        _round(2, 1, "2024-01-01", "C", 60, 0, place="Chapel"),
        _round(3, 1, "2024-01-01", "C", -4, 0),
        _round(4, 1, "2024-01-01", "C", 10, 0, flagged=True),
        _round(5, 1, "2024-01-01", "C", 10, 0, place="Mill"),
    ]
    _check(62, 0, (rows,), 116)


def test_62_1_counts_concordant_district_pairs():
    rows = [
        _round(1, 1, "2024-01-01", "C", 0, 100),
        _round(2, 1, "2024-01-01", "C", 0, 100),
        _round(3, 1, "2024-01-01", "C", 0, 50, place="Chapel"),
        _round(4, 1, "2024-01-01", "C", 0, -1, place="Market"),
        _round(5, 1, "2024-01-01", "K", 0, 999, place="Mill"),
    ]
    # Tannery n=2 s=200, Chapel 1/50, Market 1/-1, Foundry 0/0, Mill 0/0.
    # Concordant: T-C, T-M, T-F, T-Mi, C-F, C-Mi. Market against Foundry and Mill is discordant.
    _check(62, 1, (rows,), 6)


def test_62_2_counts_make_up_rounds():
    rows = [
        _round(1, 1, "2024-02-25", "R", 0, 0, place="Mill"),
        _round(2, 1, "2024-03-03", "C", 0, 0),
        _round(3, 1, "2024-03-04", "C", 0, 0),
        _round(4, 2, "2024-03-01", "R", 0, 0),
        _round(5, 2, "2024-03-01", "C", 0, 0),
    ]
    _check(62, 2, (rows,), 1)


def test_62_3_sums_later_cleaned_panes_of_top_day_buildings():
    rows = [
        _round(1, 1, "2024-01-05", "R", 0, 0),
        _round(2, 2, "2024-01-05", "R", 0, 0),
        _round(3, 3, "2024-01-09", "R", 0, 0),
        _round(4, 3, "2024-01-09", "R", 0, 0),
        _round(5, 1, "2024-01-06", "C", 7, 0, place="Mill"),
        _round(6, 2, "2024-01-05", "C", 100, 0),
        _round(7, 2, "2024-01-04", "C", 100, 0),
        _round(8, 2, "2024-02-01", "C", -2, 0),
        _round(9, 3, "2024-02-01", "C", 100, 0),
    ]
    _check(62, 3, (rows,), 5)


def test_empty_populations_give_zero():
    for domain in (60, 62):
        for index in range(4):
            assert answer(domain, index, ([],)) == 0
    for index in range(4):
        assert answer(61, index, ([], [])) == 0


def test_unknown_question_raises():
    with pytest.raises(ValueError):
        answer(60, 4, ([],))
    with pytest.raises(ValueError):
        answer(63, 0, ([],))
