"""Months between two days, the last day of a month and pairs of rows, and the rule on months.

["months", d1, d2, RULE] counts the months from d1 to d2: "clamped" counts whole months, n months
after d1 keeping its day of the month or the last day of a shorter month (31 January to 28
February is 1); "day" counts whole months reached only on the same day of the month (that is 0);
"calendar" counts the months from the month of d1 to that of d2. It is undefined where d2 is before
d1. ["month_end", d] is the last day of the month of d. {"pairs": S} reads every pair of two
different rows of an earlier step S once, the columns of one ending in _a and of the other in _b.

A number of whole months stands only where the question says how a month without the day of the
month of d1 counts, and a number of calendar months only where it speaks of calendar months: the
readings give other figures. Pairs of groups are taken over the groups the question says take
part, as an average across groups is. Under the request "spans" the draft of a question that
speaks of months, or of pairs, describes these; every other draft is that of "safe".
"""

from __future__ import annotations

import pytest

from tests.test_span_draft_plan import TEXTILE, TREATMENTS, one
from trial import span_draft_prompt
from trial.span_draft_catalog import catalog
from trial.span_draft_cover import UNSAID, uncovered
from trial.span_draft_path import CHOSEN, Path
from trial.span_draft_plan import PlanError, compile_plan
from trial.span_staged_eval import detail, execute


def figure(plan: dict, rows=TREATMENTS) -> int:
    return execute(compile_plan(plan, catalog(TEXTILE)).sql, TEXTILE, rows, None)


def span(first: str, last: str, rule: str) -> int:
    rows = [detail(1, last, "B", "Amber", 1, 1)]
    return figure(one([], ["from", "rows", ["sum", ["months", first, "treatment_day", rule]]]), rows)


@pytest.mark.parametrize(
    ("first", "last", "clamped", "day", "calendar"),
    [
        ("2025-01-31", "2025-02-28", 1, 0, 1),
        ("2024-01-31", "2024-02-29", 1, 0, 1),
        ("2024-01-31", "2024-02-28", 0, 0, 1),
        ("2025-01-15", "2025-02-14", 0, 0, 1),
        ("2025-01-15", "2025-02-15", 1, 1, 1),
        ("2025-01-31", "2025-03-30", 1, 1, 2),
        ("2025-01-31", "2025-03-31", 2, 2, 2),
        ("2024-02-29", "2025-02-28", 12, 11, 12),
        ("2025-03-10", "2025-03-10", 0, 0, 0),
    ],
)
def test_the_months_between_two_days_under_each_rule(
    first: str, last: str, clamped: int, day: int, calendar: int
) -> None:
    assert span(first, last, "clamped") == clamped
    assert span(first, last, "day") == day
    assert span(first, last, "calendar") == calendar


def test_months_are_undefined_before_the_first_day_and_month_end_is_the_last_day() -> None:
    # A sum over nothing defined is 0: every treatment of May 2025 is before 1 June 2025.
    assert (
        figure(one([], ["from", "rows", ["sum", ["months", "2025-06-01", "treatment_day", "clamped"]]])) == 0
    )
    ends = one(
        [{"calc": {"e": ["month_end", "treatment_day"]}}], ["from", "s", ["count", ["eq", "e", "2025-05-31"]]]
    )
    assert figure(ends) == 5
    leap = [detail(1, "2024-02-10", "B", "Amber", 1, 1)]
    assert (
        figure(
            one([{"calc": {"e": ["month_end", "treatment_day"]}}], ["from", "s", ["max", ["day", "e"]]]), leap
        )
        == 29
    )
    with pytest.raises(PlanError):
        compile_plan(
            one([], ["from", "rows", ["sum", ["months", "2025-01-01", "treatment_day"]]]), catalog(TEXTILE)
        )


PAIRS = {
    "steps": [
        {
            "name": "h",
            "from": "places",
            "do": [{"calc": {"n": ["rows", ["count"]], "m": ["rows", ["sum", "fabric_metres"]]}}],
        },
        {
            "name": "p",
            "from": {"pairs": "h"},
            "do": [
                {
                    "filter": [
                        "or",
                        ["and", ["gt", "n_a", "n_b"], ["gt", "m_a", "m_b"]],
                        ["and", ["lt", "n_a", "n_b"], ["lt", "m_a", "m_b"]],
                    ]
                }
            ],
        },
    ],
    "answer": ["from", "p", ["count"]],
    "empty": 0,
}


def test_pairs_read_every_pair_of_two_different_rows_once() -> None:
    # Amber 2 rows and 50 metres, Madder 2 and 115, Lichen 0 and 0, Flax 1 and 12: of the six pairs
    # only Amber and Madder tie on rows.
    assert figure(PAIRS) == 5
    every = {**PAIRS, "steps": PAIRS["steps"][:1] + [{"name": "p", "from": {"pairs": "h"}}]}
    assert figure(every) == 6
    with pytest.raises(PlanError):
        compile_plan({**PAIRS, "steps": [{"name": "p", "from": {"pairs": "rows"}}]}, catalog(TEXTILE))


def test_pairs_of_groups_are_taken_over_the_groups_the_question_says_take_part() -> None:
    compiled = compile_plan(PAIRS, catalog(TEXTILE))
    assert [(shape, over) for shape, over, _ in compiled.features.spread] == [("every", "place")]
    silent = (
        "Of the pairs of dye houses, in how many does the house with more treatments also treat more metres?"
    )
    said = silent + " A house with no treatment counts as 0."
    assert [w for w in uncovered(silent, TEXTILE, compiled.features) if w.startswith("spread:")]
    assert not [w for w in uncovered(said, TEXTILE, compiled.features) if w.startswith("spread:")]


def test_a_number_of_months_stands_only_where_the_question_says_how_it_counts() -> None:
    def held(question: str, rule: str) -> list[str]:
        plan = one([], ["from", "rows", ["sum", ["months", "2025-01-31", "treatment_day", rule]]])
        compiled = compile_plan(plan, catalog(TEXTILE))
        return [w for w in uncovered(question, TEXTILE, compiled.features) if w.startswith("months:")]

    silent = "How many whole months after 31 January 2025 was each treatment, added up?"
    (found,) = held(silent, "clamped")
    assert UNSAID in found
    for said in (
        silent + " A month shorter than the 31st ends on its last day.",
        silent + " n months later keeps the day of the month, or is the last day of a shorter month.",
        silent + " (31 January plus one month is 28 February.)",
    ):
        assert held(said, "clamped") == [], said
    assert held("How many calendar months after January 2025 was each treatment, added up?", "calendar") == []
    assert held("How many months after January 2025 was each treatment, added up?", "calendar")


def test_under_spans_the_rule_on_months_refuses_without_a_repair_turn() -> None:
    from trial.framework_compare import payload

    plan = (
        '{"plan": {"steps": [], "answer": ["from", "rows", ["sum", ["months", "2025-01-31", "treatment_day", '
        '"clamped"]]], "empty": 0}}'
    )
    bodies: list[dict] = []

    def model(body: dict) -> dict:
        bodies.append(body)
        return payload(
            '{"same": true}' if body["max_completion_tokens"] == span_draft_prompt.SAME_TOKENS else plan
        )

    question = "How many whole months after 31 January 2025 was each treatment, added up?"
    found = Path(model, CHOSEN, repair=True, naming="periods").outcome(question, payload(plan), TEXTILE)
    assert found.kind == "refused" and any(r.startswith("months:") for r in found.reasons)
    assert not [
        b
        for b in bodies
        if len(b["messages"]) > 2 and b["max_completion_tokens"] != span_draft_prompt.SAME_TOKENS
    ]
    assert Path(model, CHOSEN, naming="safe").outcome(question, payload(plan), TEXTILE).kind == "sql"


def test_the_request_spans_describes_months_and_pairs_only_where_the_question_speaks_of_them() -> None:
    draft = span_draft_prompt.draft
    plain = "How many treatments are there?"
    assert draft(plain, TEXTILE, naming="spans") == draft(plain, TEXTILE, naming="safe")
    months = draft("How many months passed?", TEXTILE, naming="spans")["messages"][0]["content"]
    assert '["months", d1, d2, RULE]' in months and '{"pairs": S}' not in months
    pairs = draft("How many pairs of houses?", TEXTILE, naming="spans")["messages"][0]["content"]
    assert '{"pairs": S}' in pairs and '["months", d1, d2, RULE]' not in pairs
    assert Path(lambda body: None).naming == "algebra"
    compiled = compile_plan(PAIRS, catalog(TEXTILE))
    assert span_draft_prompt.rendering(compiled, "spans") == span_draft_prompt.rendering(compiled, "safe")


def test_the_reader_and_the_request_know_more_ways_to_speak_of_months_and_of_groups() -> None:
    from tests.test_span_draft_plan import MAINTENANCE
    from trial.span_draft_cover import taking_part

    for every in (
        "A house with no Rinsed treatment has 0, and all four houses take part.",
        "Take the four dye houses, a house with no Rinsed treatment having a total of 0.",
    ):
        assert taking_part(every, TEXTILE, "place") == "every", every
    assert taking_part(
        "A region with no work order has both totals at 0 and does not count.", MAINTENANCE, "region"
    ) == ("matched")
    assert span_draft_prompt._MONTH_WORDS.search(
        "How many inspections took place on the last day of their month?"
    )
    assert span_draft_prompt._MONTH_WORDS.search("rows in the first days of each month")
    assert not span_draft_prompt._MONTH_WORDS.search("How many inspections in May 2025?")
