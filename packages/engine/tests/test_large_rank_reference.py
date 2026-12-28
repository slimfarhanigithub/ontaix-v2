"""Independent area-rate checks on small, synthetic visible releases."""

import pytest

from trial.large_rank_reference import expected

HIGH = 2**63 - 1
LOW = -(2**63)
BASE = {
    "kind": "area_rate",
    "score_codes": ["H"],
    "score_flag": "any",
    "numerator": "cents",
    "numerator_codes": [],
    "denominator": "quantity",
    "best": "max",
    "tie": "first",
    "value": "cents",
    "value_codes": ["R"],
    "value_flag": "any",
}


def _rows(*events: tuple[str, str, int, int, bool]) -> tuple:
    return (
        tuple(
            (i, 42, "2000-02-29", code, units, cents, None, area, flag)
            for i, (area, code, units, cents, flag) in enumerate(events, 1)
        ),
    )


@pytest.mark.parametrize("sign", [1, -1])
def test_adjacent_scores_and_totals_beyond_bigint(sign):
    # With k = 2*HIGH, the positive scores are (k-2)/(k-1) and (k-1)/k.
    # The two 39-digit products differ by one. Force ties to pick the wrong area.
    rows = _rows(
        ("A", "H", HIGH, sign * (HIGH - 1), False),
        ("A", "H", HIGH - 1, sign * (HIGH - 1), False),
        ("B", "H", HIGH, sign * HIGH, False),
        ("B", "H", HIGH, sign * (HIGH - 1), False),
        ("A", "R", 0, LOW, True),
        ("B", "R", 0, HIGH, True),
        ("A", "R", 0, LOW, True),
        ("B", "R", 0, HIGH, True),
    )
    assert expected(dict(BASE, best="max" if sign == 1 else "min"), rows) == 2 * HIGH
    assert expected(dict(BASE, best="min" if sign == 1 else "max", tie="last"), rows) == 2 * LOW


@pytest.mark.parametrize("best", ["min", "max"])
def test_exact_negative_tie_and_zero_denominator(best):
    rows = _rows(
        ("Z", "H", 6, -2, False),
        ("Z", "R", 9, 12, True),
        ("A", "H", 3, -1, True),
        ("A", "R", 9, 14, False),
        ("ZZ", "H", 0, HIGH, False),
        ("ZZ", "R", 9, 999, False),
        ("0", "R", 9, -777, False),
    )
    assert expected(dict(BASE, best=best, tie="first"), rows) == 14
    assert expected(dict(BASE, best=best, tie="last"), rows) == 12


def test_independent_filters_and_zero_quantity_events():
    rows = _rows(
        ("A", "H", 0, 10, False),
        ("A", "S", 2, -999, False),
        ("A", "R", HIGH, 7, True),
        ("A", "R", HIGH, 71, False),
        ("B", "H", 1, 4, False),
        ("B", "S", 1, 12, False),
        ("B", "H", 1, 100, True),
        ("B", "R", 0, 8, True),
    )
    p = dict(BASE, score_codes=["H", "S"], numerator_codes=["H"], score_flag="clear", value_flag="set")
    assert expected(p, rows) == 7
    assert expected(dict(p, numerator_codes=[]), rows) == 8
    assert expected(dict(p, score_flag="set"), rows) == 8
    assert expected(dict(p, value_flag="clear"), rows) == 71
    assert expected(dict(p, value_flag="any", value="quantity"), rows) == 2 * HIGH
    assert expected(dict(p, value_codes=[], value_flag="any", value="count"), rows) == 4
    assert expected(dict(p, value_codes=["S"]), rows) == 0


def test_quantity_share_count_density_and_per_row_means_ignore_parents():
    # Only B has a matching parent. Both areas remain eligible for area rates.
    rows = (
        ((99, "1999-12-31", 1, "X"),),
        (
            (1, 42, "2000-01-01", "H", 5, 6, None, "A", False),
            (2, 42, "2000-01-01", "S", 1, 4, None, "A", False),
            (3, 99, "2000-01-01", "H", 1, 7, None, "B", False),
            (4, 99, "2000-01-01", "H", 0, 9, None, "B", True),
            (5, 99, "2000-01-01", "S", 1, 2, None, "B", False),
        ),
    )
    p = dict(BASE, score_codes=[], numerator_codes=["H"], value_codes=[])
    assert expected(dict(p, numerator="quantity"), rows) == 10
    assert expected(dict(p, numerator="count"), rows) == 18
    mean = dict(p, numerator_codes=[], denominator="count")
    assert expected(dict(mean, numerator="quantity"), rows) == 10
    assert expected(dict(mean, numerator="cents"), rows) == 18
    assert expected(dict(mean, numerator="count", tie="last"), rows) == 18


def test_empty_no_matching_scores_and_no_positive_total():
    assert expected(BASE, _rows()) == 0
    assert expected(BASE, _rows(("A", "R", 2, 9, True))) == 0
    rows = _rows(("A", "R", 2, 9, True), ("A", "H", 0, LOW, True))
    assert expected(BASE, rows) == 0
    assert expected(dict(BASE, denominator="count"), rows) == 9


def test_missing_numerator_is_zero_and_can_beat_a_negative_score():
    rows = _rows(
        ("A", "H", HIGH, LOW, False),
        ("A", "R", 0, 17, False),
        ("B", "S", HIGH, LOW, False),
        ("B", "R", 0, 19, False),
    )
    p = dict(BASE, score_codes=["H", "S"], numerator_codes=["H"])
    assert expected(p, rows) == 19
    assert expected(dict(p, best="min"), rows) == 17


def test_requires_area_rate_and_valid_narrowing():
    with pytest.raises(ValueError):
        expected({"kind": "parent_winners"}, _rows())
    with pytest.raises(ValueError):
        expected(dict(BASE, numerator_codes=["S"]), _rows())
