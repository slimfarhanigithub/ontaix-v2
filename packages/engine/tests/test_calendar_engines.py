"""Only exact integral cells and complete prior or new observations can pass."""

from decimal import Decimal

import pytest

from trial.calendar_engines import classify, scalar, verify_source


@pytest.mark.parametrize(
    "value", [None, True, 1.0, Decimal("1.2"), Decimal("NaN"), "1.0", "001", "1e4", 10**38]
)
def test_invalid_integer_cells(value):
    with pytest.raises(ValueError):
        scalar(value)


def test_precision_and_cardinality():
    n = 2**53 + 1
    assert scalar(str(n)) == scalar(Decimal(n)) == n
    assert classify([[n]], n) == ("correct", n)
    assert classify([[-n]], n) == ("wrong_number", -n)
    for result in ([], [[1], [1]], [[1, 2]], [[None]], [[True]], [[float(n)]]):
        assert classify(result, n)[0] == "invalid"


def test_read_back_is_typed_and_exact():
    row = (1, 3, "2024-02-29", "C", 0, 2**53 + 1, None, "East", False)
    verify_source([row], [list(row)])
    verify_source([], [])
    for changed in (
        [],
        [row, row],
        [row[:-1] + (0,)],
        [row[:6] + ("",) + row[7:]],
        [row[:5] + (float(row[5]),) + row[6:]],
    ):
        with pytest.raises((ValueError, RuntimeError, AssertionError)):
            verify_source([row], changed)
