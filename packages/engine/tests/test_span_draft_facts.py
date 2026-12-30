"""The request "facts" of the drafting route: a missing fact named as the business fact itself,
and a rendering that says which groups take part.

Under "facts" the reply names a missing fact as a short noun phrase of its own, and the platform
only trims it (`span_draft_name.fact`): no part of the name stands in for the whole, and no word
of the question replaces one of the name. The comparison sees `Compiled.part_text`: a group over
the listed places or regions that occur among the rows of a step says that one without any of
those rows takes no part. Nothing here calls a model.
"""

from __future__ import annotations

import pytest

from tests.test_span_evidence_breadth import RELEASES
from trial import span_draft_prompt
from trial.framework_compare import payload
from trial.span_draft_catalog import catalog
from trial.span_draft_model import Saved
from trial.span_draft_name import fact, phrase
from trial.span_draft_path import Checks, Path
from trial.span_draft_plan import compile_plan
from trial.span_staged_eval import detail, execute, parent

MAINTENANCE = RELEASES["maintenance"]
TEXTILE = RELEASES["textile"]
DRYING = (
    "How long, in hours, did each Fixed batch spend drying at Lichen, from the end of fixing to the "
    "moment it was dry, on average?"
)


def _never(body: dict) -> dict:
    raise AssertionError("a model call")


def test_the_route_keeps_a_fact_the_question_only_describes_in_the_words_that_name_it() -> None:
    # The words of the question hold "drying" and not the fact: taken as a run of the question,
    # the name loses the word that makes it the fact.
    assert phrase("drying time", DRYING, TEXTILE) == "drying"
    found = Path(_never, Checks(), naming="periods").decide(
        DRYING, payload('{"missing": "drying time"}'), TEXTILE
    )
    assert found.kind == "gap" and found.missing == ("drying time",) and not found.attempted


@pytest.mark.parametrize(
    ("name", "taken"),
    [
        ("drying time", "drying time"),
        ("the drying times of each batch", "drying times"),
        ("drying time per batch", "drying time"),
        ("drying time in hours", "drying time"),
        ("Drying-time", "drying time"),
        ("the operator status", "operator"),
        ("today's date", "today's date"),
        ("time of day", "time of day"),
        ("the operator who dried each batch", "operator"),
        ("age", "age"),
    ],
)
def test_a_fact_is_trimmed_and_never_replaced_by_words_of_the_question(name: str, taken: str) -> None:
    assert fact(name, DRYING, TEXTILE) == taken


def test_a_name_without_a_word_of_content_is_left_as_drafted() -> None:
    assert fact("the batch", DRYING, TEXTILE) is None
    found = Path(_never, Checks(), naming="periods").decide(
        DRYING, payload('{"missing": "the batch"}'), TEXTILE
    )
    assert found.kind == "gap" and found.missing == ("the batch",)


def test_a_word_of_the_question_does_not_replace_a_word_of_the_name() -> None:
    question = "How many patients aged 65 or older had an Abnormal result in 2025?"
    clinic = RELEASES["clinic"]
    assert phrase("age", question, clinic) == "aged"
    assert fact("age", question, clinic) == "age"


def test_the_earlier_requests_still_take_the_words_of_the_question() -> None:
    for naming in ("records", "days", "words"):
        path = Path(_never, Checks(), naming=naming)
        found = path.decide(DRYING, payload('{"missing": "drying time"}'), TEXTILE)
        assert found.missing == ("drying",), naming


def test_the_request_facts_differs_from_records_only_in_how_a_missing_fact_is_named() -> None:
    for draft in (span_draft_prompt.draft, span_draft_prompt.second):
        facts = draft("q", MAINTENANCE, naming="facts")
        records = draft("q", MAINTENANCE, naming="records")
        assert facts != records and facts["messages"][1] == records["messages"][1]
        system_facts, system_records = facts["messages"][0]["content"], records["messages"][0]["content"]
        language = system_records[system_records.index("THE PLAN LANGUAGE") :]
        assert system_facts.endswith(language)
        assert "the business fact" in system_facts and "the business fact" not in system_records
    repair = span_draft_prompt.repair("q", MAINTENANCE, "{}", "why", naming="facts")
    assert repair["messages"][0] == span_draft_prompt.draft("q", MAINTENANCE, naming="facts")["messages"][0]
    assert Path(Saved()).naming == "algebra"


# Work order 3 is of Basin and has no operation; Heath and Iron Valley have no work order.
ORDERS = [
    parent(1, "2025-04-30", 9000, "Basin"),
    parent(2, "2025-05-01", 100, "Orchard"),
    parent(3, "2025-05-01", -50, "Basin"),
    parent(4, "2025-05-01", 100, "Nowhere"),
]
OPERATIONS = [
    detail(1, "2025-05-02", "C", "Pulley", 40, 5000, False),
    detail(2, "2025-05-03", "C", "Piston", 5, 50, False),
]
FROM_PARENTS = {
    "steps": [
        {
            "name": "totals",
            "from": "parents",
            "do": [
                {"filter": ["eq", ["year", "request_day"], 2025]},
                {"group": ["service_region"], "agg": {"total": ["sum", "authorised_cents"]}},
                {"top": {"order": [["total", "asc"], ["service_region", "asc"]], "n": 1}},
            ],
        }
    ],
    "answer": ["from", "totals", ["min", "total"]],
    "empty": 0,
}
FROM_REGIONS = {
    "steps": [
        {
            "name": "totals",
            "from": "regions",
            "do": [
                {
                    "calc": {
                        "total": [
                            "parents",
                            ["sum", "authorised_cents", ["eq", ["year", "request_day"], 2025]],
                        ]
                    }
                },
                {"top": {"order": [["total", "asc"], ["service_region", "asc"]], "n": 1}},
            ],
        }
    ],
    "answer": ["from", "totals", ["min", "total"]],
    "empty": 0,
}
TAKES_PART = "only a service_region with at least one of these rows takes part"


def test_the_rendering_of_facts_says_that_a_group_without_rows_takes_no_part() -> None:
    compiled = compile_plan(FROM_PARENTS, catalog(MAINTENANCE))
    shown = span_draft_prompt.rendering(compiled, "facts")
    assert TAKES_PART in shown and "it does not take part as 0" in shown
    # The other requests show what their saved comparisons saw.
    for naming in ("records", "days", "ends", "words", "own"):
        assert TAKES_PART not in span_draft_prompt.rendering(compiled, naming), naming
    assert span_draft_prompt.rendering(compiled, "records") == compiled.text
    # The two plans differ exactly there: Orchard, the smallest region with a work order of 2025,
    # holds 100; Heath and Iron Valley, with none, are 0 from the listed regions.
    assert execute(compiled.sql, MAINTENANCE, OPERATIONS, ORDERS) == 100
    whole = compile_plan(FROM_REGIONS, catalog(MAINTENANCE))
    assert execute(whole.sql, MAINTENANCE, OPERATIONS, ORDERS) == 0
    assert "takes part" not in span_draft_prompt.rendering(whole, "facts")
    assert whole.part_text == whole.text


# Per set, the absent facts whose name the registry holds, from the saved replies: under the
# route of "words" (the name taken as words of the question; the request "records" names a fact
# with the same paragraph and its absent facts were drafted under "words"), and under "facts".
# Set U2 was written for this request and frozen with its names before it was drafted; its count
# under "records" is that of its one run under that request.
CREDITED: dict[str, tuple[int, int, int]] = {
    # set: (absent facts, words, facts)
    "A": (3, 1, 3),
    "B": (3, 3, 1),
    "C": (3, 2, 2),
    "D": (3, 0, 3),
    "E": (3, 1, 2),
    "F": (6, 5, 6),
    "G": (3, 2, 3),
    "H": (6, 4, 5),
    "I": (6, 6, 5),
    "J": (6, 4, 6),
    "K": (6, 5, 4),
    "N": (8, 7, 7),
    "P": (8, 7, 8),
    "Q": (4, 2, 4),
    "R": (8, 5, 6),
    "S": (8, 5, 7),
    "L": (3, 2, 3),
    "M": (18, 16, 16),
    "W": (90, 55, 63),
    "V2": (36, 28, 31),
    "U": (20, 20, 20),
}
CREDITED_U2 = (24, 9, 21)  # absent facts, "records", "facts"


def _credited(name: str, naming: str) -> int:
    from tests.span_draft_sets import measure, registered, sets
    from trial.end_score import correct_gap

    saved = SAVED_REPLIES
    count = 0
    for case in sets()[name]:
        if case.kind != "absent":
            continue
        row = measure(case, saved, repair=True, naming=naming)  # type: ignore[arg-type]
        count += row.outcome == "missing" and correct_gap([row.missing], list(registered(case.key)))
    return count


SAVED_REPLIES = Saved()


@pytest.mark.parametrize("name", sorted(CREDITED))
def test_the_registry_holds_the_names_recorded_for_each_request(name: str) -> None:
    from tests.span_draft_sets import sets

    absent, words, facts = CREDITED[name]
    assert sum(c.kind == "absent" for c in sets()[name]) == absent
    assert _credited(name, "words") == words
    assert _credited(name, "facts") == facts


def test_set_u2_is_named_as_recorded_under_both_requests() -> None:
    absent, records, facts = CREDITED_U2
    assert absent == 24
    assert _credited("U2", "records") == records
    assert _credited("U2", "facts") == facts
    # Over the development sets with a registry, and set U.
    assert sum(v[1] for v in CREDITED.values()) == 180 and sum(v[2] for v in CREDITED.values()) == 205


def test_a_group_over_the_rows_says_it_too_and_a_group_over_another_column_does_not() -> None:
    over_rows = {
        "steps": [
            {
                "name": "by_workshop",
                "from": "rows",
                "do": [{"group": ["workshop"], "agg": {"n": ["count"]}}],
            }
        ],
        "answer": ["from", "by_workshop", ["max", "n"]],
        "empty": 0,
    }
    compiled = compile_plan(over_rows, catalog(MAINTENANCE))
    assert "only a workshop with at least one of these rows takes part" in compiled.part_text
    assert "takes part" not in compiled.text
    per_order = {
        "steps": [
            {
                "name": "by_order",
                "from": "rows",
                "do": [{"group": ["work_order_id"], "agg": {"n": ["count"]}}],
            }
        ],
        "answer": ["from", "by_order", ["max", "n"]],
        "empty": 0,
    }
    compiled = compile_plan(per_order, catalog(MAINTENANCE))
    assert compiled.part_text == compiled.text


def test_set_g2_under_facts_admits_thirteen_exact_statements_on_the_saved_replies() -> None:
    # One run under "facts": the five questions that count a group with nothing as 0 drew the plan
    # from the listed regions, the eight others the plan over the groups that occur, whose
    # rendering says so; the comparison accepted all thirteen and no repair turn was taken.
    from tests.span_draft_sets import judge, sets
    from trial.span_draft_path import CHOSEN

    path = Path(SAVED_REPLIES, CHOSEN, repair=True, naming="facts")
    for case in sets()["G2"]:
        r = RELEASES[case.release]
        found = path.outcome(case.question, path.model(path.request(case.question, r)), r)
        assert found.kind == "sql" and not found.turned, case.key
        assert found.compiled is not None and judge(found.compiled.sql, case) == "exact", case.key
        shown = span_draft_prompt.rendering(found.compiled, "facts")
        everyone = case.key in ("G2-1", "G2-4", "G2-7", "G2-10", "G2-13")
        assert ("takes part" in shown) != everyone, case.key
