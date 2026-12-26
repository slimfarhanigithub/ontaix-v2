"""Independent checks for the reference and the limits of the T-001 numeric contract."""

from decimal import Decimal
from fractions import Fraction

import pytest

from trial.questions import Kind, Question, is_correct
from trial.score_drafting import correct_answer


@pytest.mark.parametrize(
    ("kind", "target", "raw", "accepted"),
    [
        ("amount", "2", "2.01" + "0" * 30 + "1", False),
        ("amount", "2", "1.98" + "9" * 32, False),
        ("amount", "2", "2.01", True),
        ("amount", "2", "1.99", True),
        ("amount", "-2", "-1.98" + "9" * 32, False),
        ("rate", "90.1", "0.9004" + "9" * 33, False),
        ("rate", "90", "0.9004" + "9" * 33, True),
        ("rate", "90.1", "0.9005", True),
        ("rate", "100", "100.0001", False),
        ("rate", "0", "-0.01", False),
        ("rate", "0", "0.00", True),
        ("rate", "100", "1", True),
        ("rate", "1", "1", True),
        ("rate", "100", "100", True),
    ],
)
def test_preserve_digits_until_the_final_comparison(
    kind: Kind, target: str, raw: str, accepted: bool
) -> None:
    q = Question("test", "How much?", kind, Decimal(target), "metric", ("ops",))
    row = {
        "sql": "SELECT sum(value) FROM item",
        "figure": raw,
        "in_release_catalog": True,
        "executed_by_engine": False,
    }
    assert correct_answer(q, row) is accepted


@pytest.mark.parametrize(
    ("target", "value", "accepted"),
    [
        ("1e28", "1e28", True),
        ("-1e39", "-1e39", True),
        ("1e-35", "1e-35", True),
        ("1e-35", "-0.01", False),
        ("-1e-35", "0.01", False),
        ("1e-35", "0.01", True),
        ("1e40", "1" + "0" * 40 + ".01", True),
        ("1e40", "1" + "0" * 40 + ".0101", False),
        ("1e999999999", "0", False),
    ],
)
def test_amount_bounds_do_not_depend_on_the_reference_exponent(
    target: str, value: str, accepted: bool
) -> None:
    q = Question("test", "How much?", "amount", Decimal(target), "metric", ("ops",))
    row = {
        "sql": "SELECT sum(value) FROM item",
        "figure": value,
        "in_release_catalog": True,
        "executed_by_engine": False,
    }
    assert correct_answer(q, row) is accepted


@pytest.mark.parametrize("places", [12, 24, 30, 36])
def test_long_decimal_limits_against_rational_intervals(places: int) -> None:
    scale = 10**places

    def observed(kind: Kind, target: Decimal, raw: int) -> bool:
        q = Question("test", "How much?", kind, target, "metric", ("ops",))
        figure = Decimal(f"{raw}e-{places}")
        return is_correct(q, figure)

    for cents in (-59184, -301, -1, 0, 1, 234, 15703, 910001):
        for direction in (-1, 1):
            for step in (-1, 0, 1):
                raw = (cents + direction) * (scale // 100) + step
                accepted = abs(Fraction(cents, 100) - Fraction(raw, scale)) <= Fraction(1, 100)
                assert observed("amount", Decimal(f"{cents}e-2"), raw) is accepted, (cents, raw)

    for tenths in range(10, 998, 7):
        lower = Fraction(2 * tenths - 1, 20)
        upper = Fraction(2 * tenths + 1, 20)
        for boundary in (lower, upper):
            for units in (1, 100):
                for step in (-1, 0, 1):
                    raw = int(boundary * scale / units) + step
                    value = Fraction(raw, scale)
                    accepted = any(lower <= f < upper for f in (value, value * 100) if 0 <= f <= 100)
                    assert observed("rate", Decimal(f"{tenths}e-1"), raw) is accepted, (tenths, raw)
