"""Independent numeric checks for replaying a recorded T-001 result."""

from decimal import Decimal

from trial.questions import Kind, Question
from trial.score_drafting import correct_answer


def _result(figure: Decimal) -> dict[str, object]:
    return {
        "sql": "SELECT metric_value FROM ops.reporting.monthly_total",
        "figure": str(figure),
        "in_release_catalog": True,
        "executed_by_engine": False,
        "plan_validated": True,
        "run_error": None,
    }


def _check(kind: Kind, target: Decimal, figure: Decimal, expected: bool) -> None:
    question = Question(kind, f"What was the monthly {kind}?", kind, target, f"metrics.{kind}", ("ops",))
    assert correct_answer(question, _result(figure)) is expected, (kind, target, figure)


def test_counts_require_exact_equality_even_for_a_fractional_near_miss() -> None:
    for count in range(0, 6200, 97):
        for delta in (-1000, -1, 0, 1, 1000):
            thousandths = count * 1000 + delta
            if thousandths >= 0:
                _check("count", Decimal(count), Decimal(thousandths) / 1000, delta == 0)


def test_amounts_include_both_one_cent_limits() -> None:
    for cents in range(0, 64000, 997):
        for delta in (-101, -100, -99, 0, 99, 100, 101):
            hundredths_of_cent = cents * 100 + delta
            if hundredths_of_cent >= 0:
                _check("amount", Decimal(cents) / 100, Decimal(hundredths_of_cent) / 10000, abs(delta) <= 100)


def test_rates_on_both_sides_of_half_tenths_as_percentages_and_shares() -> None:
    for tenths in (0, 1, 9, 10, *range(17, 1000, 17), 999, 1000):
        for delta in (-501, -500, -499, 0, 499, 500, 501):
            units = tenths * 1000 + delta
            if not 0 <= units <= 1_000_000:
                continue
            scales = (10_000, 1_000_000) if units else (10_000,)
            for scale in scales:
                # Small numbers can denote a percentage or a share. A positive half tie
                # belongs to the higher tenth, so the lower endpoint alone is inclusive.
                values = (units, units * 100) if units <= scale else (units,)
                lower = (2 * tenths - 1) * scale
                upper = (2 * tenths + 1) * scale
                accepted = any(lower <= 20 * value < upper for value in values)
                _check("rate", Decimal(tenths) / 10, Decimal(units) / scale, accepted)


def test_matching_figure_requires_valid_evidence() -> None:
    question = Question("count", "How many visits?", "count", Decimal(49), "metrics.visits", ("ops",))
    row = _result(Decimal(49))
    assert correct_answer(question, row)
    for field in ("in_release_catalog", "executed_by_engine", "sql", "figure"):
        incomplete = row.copy()
        del incomplete[field]
        assert not correct_answer(question, incomplete), field
    for invalid in (
        {"in_release_catalog": 1},
        {"executed_by_engine": None},
        {"plan_validated": False},
        {"run_error": "timeout"},
        {"refused": "unavailable"},
        {"missing": ["Visit"]},
    ):
        assert not correct_answer(question, {**row, **invalid}), invalid
