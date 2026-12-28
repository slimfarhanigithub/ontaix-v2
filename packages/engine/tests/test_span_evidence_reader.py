"""The evidence reader: what it reads from the content of a question, and what makes it refuse.

A question is read from its content items, whatever their order. Every item is used by the plan
or is a clarification that agrees with it; one word that is neither refuses the question. The
mutations below change one thing in a read question and must refuse it or change its plan.
"""

from __future__ import annotations

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.scoped_draft import _checked
from trial import span_evidence
from trial.portable_admission import screen
from trial.portable_fixtures import binding
from trial.span_staged_eval import detail, execute

WEATHER = _checked(binding(53))
assert isinstance(WEATHER, EventRelease)
BASE = "How many Drift checks have a reading count of at least 10?"
TOTAL = "What is the total adjustment cents of Drift checks?"
SPREAD = (
    "What is the difference between the highest and the lowest number of Drift checks across the networks?"
)
DRIFT = next(code for name, code in WEATHER.states if name == "Drift")
LEAK = next(code for name, code in WEATHER.states if name == "Leak")
ROWS = [
    detail(1, "2024-01-01", DRIFT, "Dune", 9, 500),
    detail(1, "2024-01-02", DRIFT, "Dune", 10, -200),
    detail(2, "2024-01-03", DRIFT, "Marsh", 11, 40),
    detail(2, "2024-01-04", LEAK, "Marsh", 10, 7000),
    detail(3, "2024-01-05", LEAK, "Ridge", 30, 1),
    detail(3, "2024-01-06", DRIFT, "Ridge", 600, 0),
    detail(4, "2024-01-07", DRIFT, "Elsewhere", 700, 900),
]
SEEN = [x for x in ROWS if x["area"] in WEATHER.permitted_areas]


def _one(question: str) -> span_evidence.Option:
    found = span_evidence.read(question, WEATHER)
    assert found.stage == "single", (question, found.reason)
    (option,) = found.options
    assert screen(option.sql, WEATHER) is None
    return option


def _figure(question: str) -> int:
    return execute(_one(question).sql, WEATHER, ROWS)


def _drift(keep) -> int:
    return sum(1 for x in SEEN if x["status"] == DRIFT and keep(x["units"]))


def test_a_question_is_read_from_its_items_and_computes_the_figure_of_its_rows() -> None:
    assert _figure(BASE) == _drift(lambda n: n >= 10)
    assert _figure(TOTAL) == sum(x["cents"] for x in SEEN if x["status"] == DRIFT)


@pytest.mark.parametrize(
    "question",
    [
        "Of the Drift checks, how many have a reading count of at least 10?",
        "Count the checks that are Drift and whose reading count is at least 10.",
        "With a reading count of at least 10, how many Drift checks are there?",
    ],
)
def test_the_order_of_the_items_does_not_change_the_plan(question: str) -> None:
    assert _one(question).sql == _one(BASE).sql


@pytest.mark.parametrize(
    ("question", "reason"),
    [
        (BASE + " A reading count of exactly 10 does not count.", "contradicting-note:edge"),
        (TOTAL + " Negative amounts are ignored.", "contradicting-note:sign_out"),
        ("How many consecutive Drift checks have a reading count of at least 10?", "residual:"),
        ("How many alternating Drift checks have a reading count of at least 10?", "residual:"),
        ("What is the median reading count of Drift checks?", "residual:median"),
        ("What is the average reading count of Drift checks?", "residual:average"),
        ("How many Drift Leak checks have a reading count of at least 10?", "no-plan:"),
        (BASE + " Only Leak checks count.", "no-plan:"),
        ("How many Drift checks were made in the Foothills network?", "residual:foothills"),
        ("How many Drift checks were made last month?", "residual:month"),
        (TOTAL + " Give the answer in dollars.", "residual:dollars"),
        (TOTAL + " Treat negative amounts as positive.", "residual:"),
        ("How many stations had a Drift check after a Leak check?", "residual:after"),
        ("How many stations have only Drift checks?", "residual:only"),
        ("How many stations have checks that are not Drift?", "no-plan:"),
        ("How many Drift checks does the busiest station have?", "residual:busiest"),
        (
            "How many checks have a reading count of at least 10 or an adjustment of at least 100 cents?",
            "residual:",
        ),
    ],
)
def test_one_changed_or_unread_item_refuses_the_question(question: str, reason: str) -> None:
    found = span_evidence.read(question, WEATHER)
    assert found.stage == "refused" and not found.options
    assert found.reason.startswith(reason), found.reason


def test_a_swapped_bound_is_another_plan_with_another_figure() -> None:
    swapped = BASE.replace("at least", "at most")
    assert _one(swapped).sql != _one(BASE).sql
    assert _figure(swapped) == _drift(lambda n: n <= 10)
    assert _figure(BASE.replace("at least", "more than")) == _drift(lambda n: n > 10)
    assert _figure(BASE.replace("at least", "fewer than")) == _drift(lambda n: n < 10)
    assert len({_drift(lambda n: n >= 10), _drift(lambda n: n <= 10), _drift(lambda n: n < 10)}) == 3


def test_a_second_state_joined_by_or_is_read_as_either_state() -> None:
    either = "How many Drift or Leak checks have a reading count of at least 10?"
    assert _figure(either) == sum(1 for x in SEEN if x["units"] >= 10)
    assert _figure(either) != _figure(BASE)


@pytest.mark.parametrize(
    ("note", "kind"),
    [
        (" A reading count of exactly 10 counts.", "edge"),
        (" Repeated checks each count separately.", "repeat"),
        (" If there are none, the answer is 0.", "empty"),
    ],
)
def test_an_agreeing_clarification_keeps_the_plan(note: str, kind: str) -> None:
    found = span_evidence.read(BASE + note, WEATHER)
    assert found.stage == "single" and found.notes == (kind,)
    assert found.options[0].sql == _one(BASE).sql


def test_a_bound_on_a_row_or_on_a_total_is_offered_as_two_plans_that_read_differently() -> None:
    found = span_evidence.read("How many stations have more than 500 readings?", WEATHER)
    assert found.stage == "several"
    texts = [o.text for o in found.options]
    assert len(texts) == len(set(texts)) == 2
    figures = [execute(o.sql, WEATHER, ROWS) for o in found.options]
    assert all(screen(o.sql, WEATHER) is None for o in found.options)
    stations = {x["entity"] for x in SEEN}
    by_row = sum(1 for s in stations if any(x["units"] > 500 for x in SEEN if x["entity"] == s))
    by_total = sum(1 for s in stations if sum(x["units"] for x in SEEN if x["entity"] == s) > 500)
    assert sorted(figures) == sorted([by_row, by_total])


def test_a_place_without_rows_is_two_plans_until_a_clarification_names_its_zero() -> None:
    open_ = span_evidence.read(SPREAD, WEATHER)
    assert open_.stage == "several" and len(open_.options) == 2
    stated = span_evidence.read(SPREAD + " A network with no Drift checks counts as 0.", WEATHER)
    assert stated.stage == "single"
    assert stated.options[0].sql == open_.options[0].sql
    assert "counts 0" in stated.options[0].text


def test_the_summary_names_the_stage_the_residual_words_and_the_renderings() -> None:
    read = span_evidence.summary(span_evidence.read(BASE, WEATHER))
    assert read["stage"] == "single" and read["residual"] == [] and len(read["options"]) == 1
    refused = span_evidence.summary(span_evidence.read("What is the median reading count?", WEATHER))
    assert refused["stage"] == "refused" and refused["residual"] == ["median"] and refused["options"] == []


@pytest.mark.parametrize(
    "question",
    [
        "",
        "?",
        "((((",
        "How many",
        "10 10 10",
        "Drift Drift",
        "between and",
        "per per per",
        "no no no checks",
        "é" * 400,
    ],
)
def test_no_text_makes_the_reader_raise(question: str) -> None:
    found = span_evidence.read(question, WEATHER)
    assert found.stage in ("refused", "none") and not found.options


@pytest.mark.parametrize(
    "tail",
    [
        ", with each check_id counted once and 0 if none did?",
        ", counting each check once and giving 0 if there are none?",
    ],
)
def test_two_clarifications_joined_in_one_clause_are_both_read(tail: str) -> None:
    found = span_evidence.read(BASE[:-1] + tail, WEATHER)
    assert found.stage == "single" and found.notes == ("repeat", "empty")
    assert found.options[0].sql == _one(BASE).sql


def test_a_clause_with_a_condition_in_it_is_no_clarification() -> None:
    found = span_evidence.read(BASE[:-1] + " and a Leak diagnosis and 0 if none did?", WEATHER)
    assert found.stage == "refused" and not found.options
    # The condition stays in the question, where a second diagnosis beside Drift has no plan.
    assert found.reason.startswith("no-plan:") and found.notes == ("empty",)


def test_the_verb_of_the_row_noun_only_says_that_a_row_exists() -> None:
    textile = _checked(binding(51))
    verb = span_evidence.read(
        "How many fabric metres in total did the Madder dye house treat in Tinted treatments?", textile
    )
    plain = span_evidence.read(
        "What is the total fabric metres of Tinted treatments at the Madder dye house?", textile
    )
    assert verb.stage == plain.stage == "single"
    assert verb.options[0].sql == plain.options[0].sql
    negated = span_evidence.read("How many treatments were not treated at the Madder dye house?", textile)
    assert negated.stage == "refused" and negated.residual == ("not",)


@pytest.mark.parametrize(
    "question",
    [
        "What is the largest reading count of any station?",
        "What is the smallest reading count per station?",
        "What is the highest reading count in any network?",
    ],
)
def test_an_extreme_of_a_field_without_a_word_of_totalling_is_refused(question: str) -> None:
    found = span_evidence.read(question, WEATHER)
    assert found.stage == "refused"
    assert found.reason == "no-plan:an extreme of a field without a word of totalling"
    stated = span_evidence.read("What is the largest total reading count of any station?", WEATHER)
    assert stated.stage == "single" and "sum of reading_count" in stated.options[0].text
