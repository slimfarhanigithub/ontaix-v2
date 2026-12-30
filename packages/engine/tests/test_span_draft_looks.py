"""The request "looks": its second look asks for the words of the calculation that differ, and the
platform checks them against the rendering and the question.

A difference the second look names stands unless its words are written in the rendering as they
are and are one of two conventions of the plan language that the question does not address: a tie
rule by a further column where the question speaks of no tie, and the 0 of a number of days with
both end days where the later day comes first and the question speaks of no day before another.
Words that are not in the rendering, any other words, and a reply without words keep the refusal.
The draft, the repair turn and the comparison are those of "spans" word for word, so every saved
draft and comparison replays. Nothing here calls a model.
"""

from __future__ import annotations

import json

from tests.test_span_evidence_breadth import RELEASES
from trial import span_draft_prompt
from trial.framework_compare import payload
from trial.span_draft_catalog import catalog
from trial.span_draft_cover import convention
from trial.span_draft_path import CHOSEN, LOOKS, MAX_CALLS, Path
from trial.span_draft_plan import compile_plan

TEXTILE = RELEASES["textile"]
TOP = {
    "steps": [
        {
            "name": "s",
            "from": "rows",
            "do": [{"top": {"order": [["dye_cost_cents", "desc"], ["treatment_id", "asc"]], "n": 1}}],
        }
    ],
    "answer": ["from", "s", ["sum", "fabric_metres"]],
    "empty": 0,
}
DAYS = {
    "steps": [
        {
            "name": "s",
            "from": "rows",
            "do": [
                {
                    "group": ["batch_id"],
                    "agg": {"a": ["min", "treatment_day"], "b": ["max", "treatment_day"]},
                },
                {"calc": {"d": ["days", "a", "b", "both"]}},
            ],
        }
    ],
    "answer": ["from", "s", ["max", "d"]],
    "empty": 0,
}
COSTLIEST = "How many metres has the dye treatment with the largest dye cost?"
LONGEST = (
    "Over the fabric batches, what is the longest number of days from the first to the last "
    "treatment, both days counted?"
)
TIE = '{"same": false, "difference": "the question gives no tie rule"}'
FLOOR = '{"same": false, "difference": "the question does not say a negative span is 0"}'


class Calls:
    """A model that drafts `plan`, answers the comparison with `first` and the second look with
    `again`; it keeps every request."""

    def __init__(self, plan: dict, first: str, again: str | None):
        self.plan, self.first, self.again = plan, first, again
        self.bodies: list[dict] = []

    def __call__(self, body: dict) -> dict | None:
        self.bodies.append(body)
        if body["max_completion_tokens"] != span_draft_prompt.SAME_TOKENS:
            return payload(_plan(self.plan))
        reply = self.first if len(body["messages"]) == 2 else self.again
        return payload(reply) if reply is not None else None


def test_the_second_look_of_the_default_request_asks_for_the_words_that_differ() -> None:
    assert LOOKS == ("algebra", "periods", "looks")
    model = Calls(TOP, TIE, '{"same": true}')
    assert Path(model, CHOSEN, naming="periods").decide(COSTLIEST, payload(_plan(TOP)), TEXTILE).kind == "sql"
    first, again = model.bodies
    assert again == span_draft_prompt.recheck_clause(first, TIE)
    assert again["messages"][:3] == span_draft_prompt.recheck(first, TIE)["messages"][:3]
    assert '"clause"' in again["messages"][3]["content"]


def test_the_draft_and_the_comparison_of_looks_are_those_of_spans() -> None:
    # A saved draft or comparison of "spans" is the reply to the request of "looks" as well.
    for question in (COSTLIEST, LONGEST, "How many treatments per month from 2025-01-31 to 2025-03-31?"):
        assert span_draft_prompt.draft(question, TEXTILE, "none", "looks") == span_draft_prompt.draft(
            question, TEXTILE, "none", "spans"
        )
        for plan in (TOP, DAYS):
            compiled = compile_plan(plan, catalog(TEXTILE))
            shown = span_draft_prompt.rendering(compiled, "looks")
            assert shown == span_draft_prompt.rendering(compiled, "spans")
            assert span_draft_prompt.same(question, TEXTILE, shown) == span_draft_prompt.same(
                question, TEXTILE, span_draft_prompt.rendering(compiled, "spans")
            )


def test_a_tie_rule_the_question_does_not_address_is_no_difference() -> None:
    again = '{"same": false, "clause": "then treatment_id ascending", "difference": "a tie rule"}'
    found = Path(Calls(TOP, TIE, again), CHOSEN, naming="periods").outcome(
        COSTLIEST, payload(_plan(TOP)), TEXTILE
    )
    assert found.kind == "sql" and found.reasons == ()
    # Under "spans" the same reply keeps the refusal.
    spans = Path(Calls(TOP, TIE, again), CHOSEN, naming="spans")
    assert spans.decide(COSTLIEST, payload(_plan(TOP)), TEXTILE).kind == "blocked"
    # A question that speaks of ties, or of the lowest number, addresses the tie rule.
    for asked in (
        COSTLIEST + " On a tie, take the latest.",
        COSTLIEST + " On equal costs, take the lowest treatment number.",
        COSTLIEST + " Ties go to the first identifier.",
    ):
        model = Calls(TOP, TIE, again)
        assert (
            Path(model, CHOSEN, naming="periods").decide(asked, payload(_plan(TOP)), TEXTILE).kind
            == "blocked"
        ), asked


def test_the_0_of_a_day_count_the_question_does_not_address_is_no_difference() -> None:
    for clause in (
        "(0 when the second day is before the first)",
        "both included (0 when the second day is before the first)",
        "0 when the second day is before the first",
    ):
        again = json.dumps({"same": False, "clause": clause, "difference": "a floor at 0"})
        found = Path(Calls(DAYS, FLOOR, again), CHOSEN, naming="periods").decide(
            LONGEST, payload(_plan(DAYS)), TEXTILE
        )
        assert found.kind == "sql", clause
    # A question that speaks of a day before another addresses it.
    again = '{"same": false, "clause": "(0 when the second day is before the first)", "difference": "x"}'
    asked = LONGEST + " A last day before the first counts as a negative span."
    assert (
        Path(Calls(DAYS, FLOOR, again), CHOSEN, naming="periods")
        .decide(asked, payload(_plan(DAYS)), TEXTILE)
        .kind
        == "blocked"
    )


def test_any_other_difference_keeps_the_refusal() -> None:
    for again in (
        # Words that are not in the rendering.
        '{"same": false, "clause": "then batch_id ascending", "difference": "a tie rule"}',
        '{"same": false, "clause": "then treatment_id ascending, keeping all rows", "difference": "x"}',
        # Words in the rendering that are no convention.
        '{"same": false, "clause": "dye_cost_cents descending", "difference": "the wrong measure"}',
        '{"same": false, "clause": "the first 1 row", "difference": "x"}',
        # No words, words of another type, or no reply.
        '{"same": false, "difference": "a tie rule"}',
        '{"same": false, "clause": 3, "difference": "a tie rule"}',
        '{"same": false, "clause": "", "difference": "a tie rule"}',
        "then treatment_id ascending",
        None,
    ):
        model = Calls(TOP, TIE, again)
        held = Path(model, CHOSEN, naming="periods").decide(COSTLIEST, payload(_plan(TOP)), TEXTILE)
        assert held.kind == "blocked" and len(model.bodies) == 2, again


def test_no_more_calls_under_looks() -> None:
    assert MAX_CALLS == 3
    again = '{"same": false, "clause": "then treatment_id ascending", "difference": "a tie rule"}'
    model = Calls(TOP, TIE, again)
    nested = '{"plan": {"steps": []}, "answer": ["from", "rows", ["count"]], "empty": 0}'
    # Draft, repair turn and comparison: no call is left for the second look.
    Path(model, CHOSEN, repair=True, naming="periods").decide(COSTLIEST, payload(nested), TEXTILE)
    compared = [b for b in model.bodies if b["max_completion_tokens"] == span_draft_prompt.SAME_TOKENS]
    assert len(model.bodies) == 2 and len(compared) == 1


def test_convention_reads_only_words_written_in_the_rendering() -> None:
    shown = span_draft_prompt.rendering(compile_plan(TOP, catalog(TEXTILE)), "looks")
    assert convention("then treatment_id ascending", shown, COSTLIEST)
    assert convention("  then   treatment_id ascending. ", shown, COSTLIEST)
    assert not convention("then treatment_id ascending", shown.replace("treatment_id", "batch_id"), COSTLIEST)
    assert not convention("", shown, COSTLIEST)
    # A tie rule that is the whole order is the order itself, not a further column.
    assert not convention("dye_cost_cents descending, then treatment_id ascending", shown, COSTLIEST)


def _plan(plan: dict) -> str:
    return json.dumps({"plan": plan})


LAGGED = "Between consecutive treatments of the same batch, how many days pass at most?"


def _lagged(fn: str, direction: str, ends: list[str], how: str = "gap") -> dict:
    window = {"fn": fn, "of": "treatment_day", "per": ["batch_id"]}
    window["order"] = [["treatment_day", direction], ["treatment_id", "asc"]]
    return {
        "steps": [
            {
                "name": "s",
                "from": "rows",
                "do": [
                    {"window": {"other_day": window}},
                    {"filter": ["not", ["null", "other_day"]]},
                    {"calc": {"gap": ["days", *ends, how]}},
                ],
            }
        ],
        "answer": ["from", "s", ["max", "gap"]],
        "empty": 0,
    }


def test_a_number_of_days_from_the_later_day_to_the_earlier_one_is_refused_under_looks() -> None:
    # A wrong plan of the wrong-plan set (O-21): the row before in the descending order of the day
    # is the later check, so the days from it to the check are never above 0.
    for fn, direction, ends in (
        ("lag", "desc", ["other_day", "treatment_day"]),
        ("lead", "asc", ["other_day", "treatment_day"]),
        ("lag", "asc", ["treatment_day", "other_day"]),
        ("lead", "desc", ["treatment_day", "other_day"]),
    ):
        for how in ("gap", "both"):
            compiled = compile_plan(_lagged(fn, direction, ends, how), catalog(TEXTILE))
            assert compiled.features.backward, (fn, direction, ends, how)
            found = Path(Calls(TOP, TIE, None), CHOSEN, naming="periods").refusals(LAGGED, TEXTILE, compiled)
            assert [w for w in found if w.startswith("backward:")], (fn, direction, ends)
            # Earlier requests keep their rules.
            spans = Path(Calls(TOP, '{"same": true}', None), CHOSEN, naming="spans")
            assert not [w for w in spans.refusals(LAGGED, TEXTILE, compiled) if w.startswith("backward:")]


def test_a_number_of_days_from_the_earlier_day_to_the_later_one_stands() -> None:
    for fn, direction, ends in (
        ("lag", "asc", ["other_day", "treatment_day"]),
        ("lead", "desc", ["other_day", "treatment_day"]),
        ("lead", "asc", ["treatment_day", "other_day"]),
        ("lag", "desc", ["treatment_day", "other_day"]),
    ):
        compiled = compile_plan(_lagged(fn, direction, ends), catalog(TEXTILE))
        assert not compiled.features.backward, (fn, direction, ends)
    # A question that speaks of a day before another may ask for a number below 0.
    compiled = compile_plan(_lagged("lag", "desc", ["other_day", "treatment_day"]), catalog(TEXTILE))
    asked = "Counting a day before the next one as negative, " + LAGGED[0].lower() + LAGGED[1:]
    found = Path(Calls(TOP, '{"same": true}', None), CHOSEN, naming="periods").refusals(
        asked, TEXTILE, compiled
    )
    assert not [w for w in found if w.startswith("backward:")]
