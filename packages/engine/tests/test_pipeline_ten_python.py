"""Tests of the plain Python reference of the sixth multistage study, on small invented rows."""

import pytest

from trial.pipeline_ten_python import answer


def _row(row_id, entity, day, code, quantity=0, cents=0, note=None, place="Barley", condition=False):
    return (row_id, entity, day, code, quantity, cents, note, place, condition)


def _both_orders(domain, index, visible):
    forwards = answer(domain, index, visible)
    backwards = answer(domain, index, tuple(list(reversed(table)) for table in visible))
    assert forwards == backwards
    assert type(forwards) is int
    return forwards


def test_unknown_question_raises():
    with pytest.raises(ValueError):
        answer(60, 4, ([],))
    with pytest.raises(ValueError):
        answer(63, 0, ([],))


def test_oven_underbaked_euros_floor_each_row():
    details = [
        _row(1, 1, "2024-01-01", "U", 10, 1299, place="Barley"),
        _row(2, 1, "2024-01-02", "U", 12, -150, place="Millet"),
        _row(3, 1, "2024-01-03", "U", 9, 5000, place="Barley"),
        _row(4, 1, "2024-01-04", "B", 20, 5000, place="Barley"),
        _row(5, 1, "2024-01-05", "U", 20, 5000, place="Spelt"),
        _row(6, 1, "2024-01-06", "U", 10, 99, place="Millet"),
    ]
    assert _both_orders(60, 0, (details,)) == 12 - 2 + 0
    assert _both_orders(60, 0, ([],)) == 0


def test_oven_millet_above_spelt():
    details = [
        _row(1, 1, "2024-01-01", "B", 5, place="Millet"),
        _row(2, 1, "2024-01-01", "B", 4, place="Spelt"),
        _row(3, 2, "2024-01-01", "B", 5, place="Millet"),
        _row(4, 2, "2024-01-01", "D", 5, place="Spelt"),
        _row(5, 3, "2024-01-01", "B", 9, place="Millet"),
        _row(6, 4, "2024-01-01", "B", -1, place="Millet"),
        _row(7, 4, "2024-01-01", "B", -3, place="Spelt"),
        _row(8, 4, "2024-01-01", "B", 2, place="Millet"),
    ]
    assert _both_orders(60, 1, (details,)) == 2


def test_oven_discarded_after_scorched():
    details = [
        _row(1, 1, "2024-02-28", "S", place="Barley"),
        _row(2, 1, "2024-03-02", "D", place="Spelt"),
        _row(3, 1, "2024-03-03", "D", place="Spelt"),
        _row(4, 1, "2024-02-28", "D", place="Emmer"),
        _row(5, 2, "2024-03-01", "D", place="Barley"),
        _row(6, 1, "2024-02-29", "S", place="Millet"),
    ]
    assert _both_orders(60, 2, (details,)) == 2


def test_oven_underbaked_on_barley_scorched_days():
    details = [
        _row(1, 1, "2024-01-01", "S", place="Barley"),
        _row(2, 2, "2024-01-01", "S", place="Barley"),
        _row(3, 3, "2024-01-01", "U", 7, place="Spelt"),
        _row(4, 3, "2024-01-01", "U", -2, place="Emmer"),
        _row(5, 3, "2024-01-01", "U", 100, place="Barley"),
        _row(6, 3, "2024-01-02", "U", 100, place="Millet"),
        _row(7, 3, "2024-01-02", "S", place="Spelt"),
    ]
    assert _both_orders(60, 3, (details,)) == 5


def test_kennel_quarter_of_prepaid():
    parents = [(1, "2024-01-01", 400, "Ashgrove"), (2, "2024-01-01", -100, "Redhill")]
    details = [
        _row(10, 1, "2024-01-02", "W", cents=100, place="Birch"),
        _row(11, 1, "2024-01-02", "G", cents=99, place="Hazel"),
        _row(12, 2, "2024-01-02", "W", cents=-25, place="Hazel"),
        _row(13, 2, "2024-01-02", "W", cents=-26, place="Hazel"),
        _row(14, 1, "2024-01-02", "W", cents=500, place="Rowan"),
        _row(15, 1, "2024-01-02", "F", cents=500, place="Birch"),
    ]
    assert _both_orders(61, 0, (parents, details)) == 75


def test_kennel_suburb_maxima():
    parents = [
        (1, "2024-01-01", 0, "Ashgrove"),
        (2, "2024-01-01", 0, "Kingsmead"),
        (3, "2024-01-01", 0, "Redhill"),
    ]
    details = [
        _row(10, 1, "2024-01-02", "W", 30, place="Birch"),
        _row(11, 1, "2024-01-02", "W", 20, place="Hazel"),
        _row(12, 1, "2024-01-02", "W", 15, place="Hazel"),
        _row(13, 2, "2024-01-02", "W", -10, place="Rowan"),
        _row(14, 3, "2024-01-02", "F", 90, place="Rowan"),
    ]
    assert _both_orders(61, 1, (parents, details)) == 35


def test_kennel_three_months():
    parents = [
        (1, "2024-01-01", 0, "Ashgrove"),
        (2, "2024-01-01", 0, "Redhill"),
        (3, "2024-01-01", 0, "Redhill"),
    ]
    details = [
        _row(10, 1, "2023-12-31", "W", place="Birch"),
        _row(11, 1, "2024-01-01", "F", place="Rowan"),
        _row(12, 1, "2024-12-01", "G", place="Hazel"),
        _row(13, 2, "2024-03-01", "W", place="Birch"),
        _row(14, 2, "2025-03-01", "W", place="Birch"),
        _row(15, 2, "2024-03-31", "W", place="Birch"),
    ]
    assert _both_orders(61, 2, (parents, details)) == 1


def test_kennel_first_in_rowan():
    parents = [(stay, "2024-01-01", 0, "Ashgrove") for stay in (1, 2, 3, 4)]
    details = [
        _row(10, 1, "2024-01-02", "W", place="Rowan"),
        _row(11, 1, "2024-01-01", "W", place="Birch"),
        _row(20, 2, "2024-01-01", "W", place="Rowan"),
        _row(21, 2, "2024-01-01", "W", place="Hazel"),
        _row(30, 3, "2024-01-01", "W", place="Hazel"),
        _row(31, 3, "2024-01-01", "W", place="Rowan"),
        _row(40, 4, "2024-01-01", "W", place="Rowan"),
        _row(41, 4, "2024-01-05", "W", place="Rowan"),
    ]
    assert _both_orders(61, 3, (parents, details)) == 1


def test_cleaning_capped_panes():
    details = [
        _row(1, 1, "2024-01-01", "C", 61, place="Tannery"),
        _row(2, 1, "2024-01-01", "C", 60, place="Chapel"),
        _row(3, 1, "2024-01-01", "C", -5, place="Chapel"),
        _row(4, 1, "2024-01-01", "C", 10, place="Chapel", note="a\nHOLD", condition=True),
        _row(5, 1, "2024-01-01", "C", 10, place="Market"),
        _row(6, 1, "2024-01-01", "P", 10, place="Tannery"),
    ]
    assert _both_orders(62, 0, (details,)) == 115


def test_cleaning_district_pairs():
    details = [
        _row(1, 1, "2024-01-01", "C", cents=100, place="Tannery"),
        _row(2, 1, "2024-01-01", "C", cents=100, place="Tannery"),
        _row(3, 1, "2024-01-01", "C", cents=150, place="Chapel"),
        _row(4, 1, "2024-01-01", "C", cents=-10, place="Market"),
        _row(5, 1, "2024-01-01", "K", cents=999, place="Foundry"),
    ]
    # Tannery (2, 200), Chapel (1, 150), Market (1, -10), Foundry (0, 0), Mill (0, 0).
    # Tannery beats Chapel, Market, Foundry, Mill: 4. Chapel beats Foundry, Mill: 2.
    # Market against Foundry and Mill has fewer cents with more rounds. Chapel and Market tie on rounds.
    assert _both_orders(62, 1, (details,)) == 6


def test_cleaning_make_up_rounds():
    details = [
        _row(1, 1, "2024-12-28", "R", place="Mill"),
        _row(2, 1, "2025-01-04", "C", place="Market"),
        _row(3, 1, "2025-01-05", "C", place="Market"),
        _row(4, 1, "2024-12-28", "C", place="Market"),
        _row(5, 2, "2024-12-30", "C", place="Market"),
        _row(6, 1, "2024-12-29", "R", place="Mill"),
    ]
    assert _both_orders(62, 2, (details,)) == 2


def test_cleaning_after_busiest_rain_day():
    details = [
        _row(1, 1, "2024-01-05", "R", place="Mill"),
        _row(2, 2, "2024-01-05", "R", place="Market"),
        _row(3, 3, "2024-01-03", "R", place="Mill"),
        _row(4, 3, "2024-01-03", "R", place="Mill"),
        _row(5, 3, "2024-01-04", "C", 7, place="Mill"),
        _row(6, 3, "2024-01-03", "C", 100, place="Mill"),
        _row(7, 1, "2024-01-09", "C", 100, place="Mill"),
        _row(8, 3, "2024-01-02", "C", 100, place="Mill"),
        _row(9, 3, "2024-01-10", "C", -2, place="Tannery"),
    ]
    assert _both_orders(62, 3, (details,)) == 5
    assert _both_orders(62, 3, ([_row(1, 1, "2024-01-01", "C", 5)],)) == 0
