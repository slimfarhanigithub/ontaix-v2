"""The question set of trial T-001, with every expected answer read from the truth file.

The sixty questions of the reference data are planned for wave 3 (``planned`` of the truth file). Until
they exist, the trial asks these fifteen, written from the states, rules, metrics and gaps of the truth
file. Each expected figure is computed here from the truth file, never typed.
"""

from __future__ import annotations

from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal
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


def build(truth: dict[str, Any]) -> list[Question]:
    states = {
        (name, s["state"]): Decimal(s["records"])
        for name, block in truth["states"].items()
        for s in block["states"]
    }
    rules = {r["id"]: r for r in truth["rules"]}
    metrics = {m["id"]: m for m in truth["metrics"]}

    def metric(metric_id: str, month: str, plant: str | None = None) -> Decimal:
        for value in metrics[metric_id]["values"]:
            if value["month"] == month and value["plant"] == plant:
                return Decimal(value["value"])
        raise KeyError(f"{metric_id} {month} {plant}")

    def matches(rule_id: str) -> Decimal:
        return Decimal(rules[rule_id]["as_of"]["matches"])

    gaps = {g["concept"]: g for g in truth["gaps"]}
    return [
        Question(
            "Q01",
            "How many purchase orders are in the state Confirmed?",
            "count",
            states[("purchase_order", "Confirmed")],
            "states.purchase_order",
            ("erp",),
        ),
        Question(
            "Q02",
            "How many inbound deliveries have the status Arrived?",
            "count",
            states[("inbound_delivery", "Arrived")],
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


def is_correct(question: Question, value: Decimal | None) -> bool:
    """Whether a figure answers the question: exact for counts, to the cent for amounts, and to
    the tenth of a percent for rates (a share between 0 and 1 is read as a percentage)."""
    if question.expected is None or value is None:
        return False
    if question.kind == "count":
        return value == question.expected
    if question.kind == "amount":
        return abs(value - question.expected) <= Decimal("0.01")
    if question.kind == "rate":
        return any(
            abs(candidate.quantize(Decimal("0.1"), ROUND_HALF_UP) - question.expected) < Decimal("0.01")
            for candidate in (value, value * 100)
        )
    return False
