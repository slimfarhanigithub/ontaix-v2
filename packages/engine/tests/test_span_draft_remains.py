"""The request "remains" of the drafting route: the rendering says which rows of a step are read.

A step that filters or picks rows ends with fewer rows than it took. Where a later step or the
answer reads such a step, the rendering the comparison sees under "remains" says that it reads
the rows that remain at the end of the step, after its last filter, and counts or adds up these
rows. Under the earlier requests the comparison sees what their saved verdicts were given on.
Nothing here calls a model.
"""

from __future__ import annotations

from tests.test_span_evidence_breadth import RELEASES
from trial import span_draft_prompt
from trial.span_draft_catalog import catalog
from trial.span_draft_model import Saved
from trial.span_draft_path import Path
from trial.span_draft_plan import compile_plan
from trial.span_staged_eval import detail, execute

TEXTILE = RELEASES["textile"]
TREATMENTS = [
    detail(1, "2025-05-02", "B", "Amber", 40, 5000, False),
    detail(1, "2025-05-03", "B", "Amber", 10, -1250, True),
    detail(2, "2025-05-04", "X", "Madder", 25, 7200, False),
]
FILTERED = {
    "steps": [
        {
            "name": "totals",
            "from": "rows",
            "do": [
                {"group": ["dye_house"], "agg": {"metres": ["sum", "fabric_metres"]}},
                {"filter": ["gt", "metres", 30]},
            ],
        }
    ],
    "answer": ["from", "totals", ["count"]],
    "empty": 0,
}
EARLIER_LINE = "Answer: over the rows of step totals: the number of rows."
REMAINS_LINE = (
    "Answer: over the rows that remain at the end of step totals, after its last filter: the number "
    "of these rows."
)


def test_a_count_over_a_filtered_step_says_it_counts_the_rows_that_remain() -> None:
    compiled = compile_plan(FILTERED, catalog(TEXTILE))
    assert execute(compiled.sql, TEXTILE, TREATMENTS, None) == 1
    assert REMAINS_LINE in span_draft_prompt.rendering(compiled, "remains")
    for naming in ("facts", "records", "days", "ends", "words", "own"):
        shown = span_draft_prompt.rendering(compiled, naming)
        assert EARLIER_LINE in shown and "remain" not in shown, naming
    # The statement and the wording the earlier requests see do not change.
    assert compiled.text == compile_plan(FILTERED, catalog(TEXTILE)).text
    assert "remain" not in compiled.text and "remain" not in compiled.part_text


def test_an_aggregate_with_a_condition_and_a_later_step_say_it_too() -> None:
    plan = {
        "steps": [
            {"name": "kept", "from": "rows", "do": [{"filter": ["eq", "process_code", "Bleached"]}]},
            {"name": "houses", "from": "kept", "do": [{"group": ["dye_house"], "agg": {"n": ["count"]}}]},
        ],
        "answer": ["add", ["from", "kept", ["sum", "fabric_metres", ["gt", "fabric_metres", 20]]], 0],
        "empty": 0,
    }
    shown = span_draft_prompt.rendering(compile_plan(plan, catalog(TEXTILE)), "remains")
    assert "Step houses: take the rows that remain at the end of step kept, after its last filter;" in shown
    assert (
        "over the rows that remain at the end of step kept, after its last filter: the sum of "
        "fabric_metres over these rows where fabric_metres is above 20"
    ) in shown


def test_a_step_that_keeps_every_row_and_a_pick_read_as_before_or_without_a_filter() -> None:
    grouped = {
        "steps": [{"name": "g", "from": "rows", "do": [{"group": ["dye_house"], "agg": {}}]}],
        "answer": ["from", "g", ["count"]],
        "empty": 0,
    }
    compiled = compile_plan(grouped, catalog(TEXTILE))
    assert span_draft_prompt.rendering(compiled, "remains") == span_draft_prompt.rendering(compiled, "facts")
    picked = {
        "steps": [
            {
                "name": "top",
                "from": "rows",
                "do": [{"top": {"order": [["fabric_metres", "desc"], ["treatment_id", "asc"]], "n": 2}}],
            }
        ],
        "answer": ["from", "top", ["sum", "fabric_metres"]],
        "empty": 0,
    }
    shown = span_draft_prompt.rendering(compile_plan(picked, catalog(TEXTILE)), "remains")
    assert "over the rows that remain at the end of step top: the sum of fabric_metres" in shown


def test_the_request_remains_drafts_as_facts_and_spans_is_the_default() -> None:
    for draft in (span_draft_prompt.draft, span_draft_prompt.second):
        assert draft("q", TEXTILE, naming="remains") == draft("q", TEXTILE, naming="facts")
    repair = span_draft_prompt.repair("q", TEXTILE, "{}", "why", naming="remains")
    assert repair == span_draft_prompt.repair("q", TEXTILE, "{}", "why", naming="facts")
    assert Path(Saved()).naming == "periods"
