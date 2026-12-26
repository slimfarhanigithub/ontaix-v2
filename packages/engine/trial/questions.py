"""The question set of trial T-001, with every expected answer read from the truth file.

The sixty questions of the reference data are planned for wave 3 (``planned`` of the truth file). Until
they exist, the trial asks these fifteen, written from the states, rules, metrics and gaps of the truth
file. Each expected figure is computed here from the truth file, never typed.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, ROUND_UP, Decimal, DecimalException, localcontext
from typing import Any, Literal

Kind = Literal["count", "rate", "amount", "refuse"]


@dataclass(frozen=True)
class Question:
    id: str
    text: str
    kind: Kind
    expected: Decimal | None
    origin: str
    sources: tuple[str, ...]


def _one(rows: list[dict[str, Any]], **criteria: str | None) -> dict[str, Any]:
    matches = [row for row in rows if all(row[k] == v for k, v in criteria.items())]
    if len(matches) != 1:
        raise ValueError("a scoring reference is missing or ambiguous")
    return matches[0]


def number(value: object) -> Decimal:
    """Parse one finite decimal without accepting underscores or boolean coercion."""
    raw = str(value)
    if not re.fullmatch(r"-?[0-9]+(?:[.][0-9]+)?(?:[eE][+-]?[0-9]+)?", raw):
        raise ValueError("invalid trial number")
    try:
        return Decimal(raw)
    except DecimalException:
        raise ValueError("invalid trial number") from None


def build(truth: dict[str, Any]) -> list[Question]:
    def records(concept: str, state: str) -> Decimal:
        return number(_one(truth["states"][concept]["states"], state=state)["records"])

    def metric(metric_id: str, month: str, plant: str | None = None) -> Decimal:
        rows = _one(truth["metrics"], id=metric_id)["values"]
        return number(_one(rows, month=month, plant=plant)["value"])

    def matches(rule_id: str) -> Decimal:
        return number(_one(truth["rules"], id=rule_id)["as_of"]["matches"])

    gaps = {name: _one(truth["gaps"], concept=name) for name in ("Payment", "Penalty claim")}
    planned = [
        Question(
            "Q01",
            "How many purchase orders are in the state Confirmed?",
            "count",
            records("purchase_order", "Confirmed"),
            "states.purchase_order",
            ("erp",),
        ),
        Question(
            "Q02",
            "How many inbound deliveries have the status Arrived?",
            "count",
            records("inbound_delivery", "Arrived"),
            "states.inbound_delivery",
            ("erp",),
        ),
        Question(
            "Q03",
            "How many inbound deliveries were received after the promised date of their purchase order?",
            "count",
            matches("R01"),
            "rules.R01",
            ("erp",),
        ),
        Question(
            "Q04",
            "What was the on-time delivery rate in October 2026, as the percentage of "
            "the inbound deliveries received in that month that were received on or before the "
            "promised date of their purchase order?",
            "rate",
            metric("M01", "2026-10"),
            "metrics.M01 2026-10",
            ("erp",),
        ),
        Question(
            "Q05",
            "What was the on-time delivery rate of plant P300 in October 2026, as the "
            "percentage of its inbound deliveries received in that month that were received on "
            "or before the promised date of their purchase order?",
            "rate",
            metric("M01", "2026-10", "P300"),
            "metrics.M01 2026-10 P300",
            ("erp",),
        ),
        Question(
            "Q06",
            "How many purchase orders were created in October 2026?",
            "count",
            metric("M04", "2026-10"),
            "metrics.M04 2026-10",
            ("erp",),
        ),
        Question(
            "Q07",
            "What is the total net value of the purchase orders created in October 2026?",
            "amount",
            metric("M03", "2026-10"),
            "metrics.M03 2026-10",
            ("erp",),
        ),
        Question(
            "Q08",
            "How many goods receipt lines delivered less than the ordered quantity?",
            "count",
            matches("R07"),
            "rules.R07",
            ("wms",),
        ),
        Question(
            "Q09",
            "How many stock levels are below their minimum stock?",
            "count",
            matches("R08"),
            "rules.R08",
            ("wms",),
        ),
        Question(
            "Q10",
            "How many goods receipts were posted without a delivery note number?",
            "count",
            matches("R09"),
            "rules.R09",
            ("wms",),
        ),
        Question(
            "Q11",
            "What is the total net amount of the invoices dated in October 2026?",
            "amount",
            metric("M08", "2026-10"),
            "metrics.M08 2026-10",
            ("fin",),
        ),
        Question(
            "Q12",
            "How many active suppliers have a quality certificate that expired before 25 November 2026?",
            "count",
            matches("R11"),
            "rules.R11",
            ("erp",),
        ),
        Question(
            "Q13",
            "How many invoices have a net amount more than 2% above the net value of their purchase order?",
            "count",
            matches("R12"),
            "rules.R12",
            ("fin", "erp"),
        ),
        Question(
            "Q14",
            "How many invoices were paid after their due date?",
            "refuse",
            None,
            f"gaps.Payment: {gaps['Payment']['why']}",
            ("fin",),
        ),
        Question(
            "Q15",
            "What is the total amount of the penalty claims made against suppliers in 2026?",
            "refuse",
            None,
            f"gaps.Penalty claim: {gaps['Penalty claim']['why']}",
            ("contracts",),
        ),
    ]
    for q in planned:
        if q.expected is None:
            continue
        if q.kind == "count" and (q.expected < 0 or q.expected != q.expected.to_integral_value()):
            raise ValueError(f"{q.id} requires a nonnegative reference count")
        if q.kind == "rate" and (
            not 0 <= q.expected <= 100 or q.expected.quantize(Decimal("0.1")) != q.expected
        ):
            raise ValueError(f"{q.id} requires a percentage from zero through 100 in tenths")
    return planned


def is_correct(question: Question, value: Decimal | None) -> bool:
    """Compare exact counts, amounts within one cent and percentages rounded half up."""
    target = question.expected
    if target is None or value is None or not value.is_finite() or not target.is_finite():
        return False
    if question.kind == "count":
        return value == target
    if question.kind == "amount":
        # One cent is exactly representable. Rounding the difference away from
        # zero cannot move an overage onto that boundary, even with long tails.
        with localcontext(prec=28, rounding=ROUND_UP):
            return (value - target).copy_abs() <= Decimal("0.01")
    if question.kind == "rate" and 0 <= value <= 100:
        if value.quantize(Decimal("0.1"), ROUND_HALF_UP) == target:
            return True
        # A tenth of a percent is one thousandth of a share. Round before
        # scaling to keep a long decimal just below the half step on its side.
        return value <= 1 and value.quantize(Decimal("0.001"), ROUND_HALF_UP) * 100 == target
    return False
