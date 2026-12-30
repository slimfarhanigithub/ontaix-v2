"""The two coverage rules on days and on differences: what each refuses and what it lets pass.
No model and no data."""

from __future__ import annotations

from tests.test_span_evidence_breadth import RELEASES
from trial.span_draft_catalog import catalog
from trial.span_draft_cover import RULES, uncovered
from trial.span_draft_plan import compile_plan

TEXTILE = RELEASES["textile"]


def reasons(question: str, plan: dict, rule: str) -> list[str]:
    features = compile_plan(plan, catalog(TEXTILE)).features
    return [w for w in uncovered(question, TEXTILE, features) if w.startswith(rule + ":")]


def counted(condition: list) -> dict:
    return {"steps": [], "answer": ["from", "rows", ["count", condition]], "empty": 0}


def test_a_written_day_of_a_plan_is_a_day_the_question_gives() -> None:
    assert "dated" in RULES
    june = counted(["between", "treatment_day", "2025-06-01", "2025-06-30"])
    assert not reasons("How many treatments ran from 1 June 2025 to 30 June 2025?", june, "dated")
    assert not reasons("How many treatments ran in June 2025?", june, "dated")
    held = reasons("How many treatments ran in the 30 days up to and including 30 June 2025?", june, "dated")
    assert len(held) == 1 and "2025-06-01" in held[0]
    moved = counted(["between", "treatment_day", ["sub", "2025-06-30", 29], "2025-06-30"])
    assert not reasons(
        "How many treatments ran in the 30 days up to and including 30 June 2025?", moved, "dated"
    )
    today = counted(["ge", "treatment_day", ["sub", "2026-12-27", 29]])
    assert reasons("How many treatments ran in the last 30 days?", today, "dated")


def test_a_difference_without_a_direction_has_no_signed_answer() -> None:
    assert "direction" in RULES
    amber = ["from", "rows", ["sum", "fabric_metres", ["eq", "dye_house", "Amber"]]]
    madder = ["from", "rows", ["sum", "fabric_metres", ["eq", "dye_house", "Madder"]]]
    signed = {"steps": [], "answer": ["sub", amber, madder]}
    unsigned = {"steps": [], "answer": ["abs", ["sub", amber, madder]]}
    plain = "What is the difference in total fabric metres between the Amber and Madder dye houses?"
    assert reasons(plain, signed, "direction")
    assert not reasons(plain, unsigned, "direction")
    for directed in (
        "How many more metres did Amber treat than Madder?",
        "By how many metres does Amber exceed Madder? Give the difference, negative if Madder leads.",
        "What is the gap in metres between Amber and Madder, Amber minus Madder?",
    ):
        assert not reasons(directed, signed, "direction")
