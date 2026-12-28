"""The word-level operators of the candidate path.

An operator reads a word the scan leaves unread, with its operands, and gives the plan one or more
readings. These tests state, on the textile, maintenance and weather fixtures:

    plans instead of a refusal    a question whose one unread word of meaning is an operator word
                                  lists plans, and one of them agrees with a query written for the
                                  question on every generated population
    consumed words                every list records the operators read and the words they consumed,
                                  and every plan the reading it took of each operator
    one plan per reading          a word with two readings lists both, each rendered differently
    composition                   two operators in one question each transform the plan
    the guard is unchanged        a word of meaning no operator consumed refuses the list, and so
                                  does an operator word whose operand is not read in full
    the cap and the request       more plans than the cap offer the skip alone; the request lists
                                  the plans of one reading in the candidate path's order, and each
                                  choice decides its own statement; plans that take two readings of
                                  an operator are not offered
    the fallback                  where the operators list nothing, the candidate path offers what
                                  the strict path offers, unless a calculating branch of it leaves a
                                  word of meaning unread: then it offers no calculation
"""

from __future__ import annotations

from functools import cache

import pytest

from tests.test_span_evidence_breadth import RELEASES, SEEDS, Case, population
from trial import (
    compose_review,
    span_evidence_choice,
    span_evidence_choice_path,
    span_evidence_fallback,
    span_evidence_operator_choice,
    span_evidence_path,
)
from trial.framework_compare import payload
from trial.span_evidence_operators import find
from trial.span_evidence_terms import lex
from trial.span_staged_eval import execute, run
from trial.suggestion_catalog import compact

_T51 = "(SELECT * FROM portable_51_dye_treatments WHERE dye_house IN ('Amber','Madder','Lichen','Flax'))"
_W52 = (
    "(SELECT * FROM portable_52_work_orders WHERE service_region IN ('Iron Valley','Basin','Orchard',"
    "'Heath'))"
)
_O52 = (
    "(SELECT o.* FROM portable_52_maintenance_operations o JOIN portable_52_work_orders w ON "
    "w.work_order_id = o.work_order_id WHERE o.workshop IN ('Spindle','Pulley','Piston') AND "
    "w.service_region IN ('Iron Valley','Basin','Orchard','Heath'))"
)
_C53 = (
    "(SELECT * FROM portable_53_instrument_checks WHERE network_name IN ('Dune','Marsh','Ridge',"
    "'Prairie','Estuary'))"
)

CASES = (
    Case(
        "occurrence-more",
        "weather",
        "occurrence",
        "How many stations had a Drift check more than once?",
        "",
        f"SELECT COUNT(*) FROM (SELECT station_id FROM {_C53} WHERE diagnosis_code = 'D' GROUP BY "
        "station_id HAVING COUNT(*) > 1)",
    ),
    Case(
        "occurrence-exactly",
        "weather",
        "occurrence",
        "How many stations had a Leak check exactly once in 2024?",
        "",
        f"SELECT COUNT(*) FROM (SELECT station_id FROM {_C53} WHERE diagnosis_code = 'W' AND check_day "
        ">= '2024-01-01' AND check_day <= '2024-12-31' GROUP BY station_id HAVING COUNT(*) = 1)",
    ),
    Case(
        "occurrence-bare",
        "textile",
        "occurrence",
        "How many fabric batches were Tinted twice?",
        "",
        f"SELECT COUNT(*) FROM (SELECT batch_id FROM {_T51} WHERE process_code = 'T' GROUP BY batch_id "
        "HAVING COUNT(*) = 2)",
    ),
    Case(
        "universal-every",
        "weather",
        "universal",
        "How many stations had every check Passed?",
        "",
        f"SELECT COUNT(*) FROM (SELECT station_id FROM {_C53} GROUP BY station_id HAVING "
        "SUM(diagnosis_code <> 'V') = 0)",
    ),
    Case(
        "universal-only",
        "maintenance",
        "universal",
        "How many work orders have only Completed operations?",
        "",
        f"SELECT COUNT(*) FROM (SELECT work_order_id FROM {_O52} GROUP BY work_order_id HAVING "
        "SUM(outcome_code <> 'C') = 0)",
    ),
    Case(
        "universal-all",
        "maintenance",
        "universal",
        "Count the work orders whose operations were all done in the Pulley workshop.",
        "",
        f"SELECT COUNT(*) FROM (SELECT work_order_id FROM {_O52} GROUP BY work_order_id HAVING "
        "SUM(workshop <> 'Pulley') = 0)",
    ),
    Case(
        "negation-never",
        "weather",
        "negation",
        "How many stations have never had a check in the Ridge network?",
        "",
        f"SELECT COUNT(*) FROM (SELECT station_id FROM {_C53} GROUP BY station_id HAVING "
        "SUM(network_name = 'Ridge') = 0)",
    ),
    Case(
        "negation-neither",
        "weather",
        "negation",
        "How many checks in 2025 were neither Drift nor Leak?",
        "",
        f"SELECT COUNT(*) FROM {_C53} WHERE check_day >= '2025-01-01' AND check_day <= '2025-12-31' "
        "AND diagnosis_code NOT IN ('D','W')",
    ),
    Case(
        "exclusion-rows",
        "weather",
        "exclusion",
        "How many checks are there, excluding those with a reading count under 10?",
        "",
        f"SELECT COUNT(*) FROM {_C53} WHERE reading_count >= 10",
    ),
    Case(
        "exclusion-unless",
        "weather",
        "exclusion",
        "Count the checks unless they are flagged exact hold.",
        "",
        f"SELECT COUNT(*) FROM {_C53} WHERE exact_hold = 0",
    ),
    Case(
        "exclusion-entities",
        "maintenance",
        "exclusion",
        "Leave out every work order that has any Cancelled operation. How many Completed operations "
        "do the remaining work orders have?",
        "",
        f"SELECT COUNT(*) FROM {_O52} o WHERE o.outcome_code = 'C' AND o.work_order_id NOT IN (SELECT "
        f"work_order_id FROM {_O52} WHERE outcome_code = 'K')",
    ),
    Case(
        "condition-only-if",
        "weather",
        "condition",
        "Count the checks only if they are marked exact hold.",
        "",
        f"SELECT COUNT(*) FROM {_C53} WHERE exact_hold = 1",
    ),
    Case(
        "sign-ignoring",
        "weather",
        "sign",
        "What is the total adjustment in cents over Dune checks, ignoring credits?",
        "",
        f"SELECT COALESCE(SUM(adjustment_cents), 0) FROM {_C53} WHERE network_name = 'Dune' AND "
        "adjustment_cents >= 0",
    ),
    Case(
        "difference-less",
        "weather",
        "difference",
        "What is the total reading count of Leak checks less the total reading count of Drift checks?",
        "",
        f"SELECT COALESCE(SUM(CASE WHEN diagnosis_code = 'W' THEN reading_count ELSE 0 END), 0) - "
        f"COALESCE(SUM(CASE WHEN diagnosis_code = 'D' THEN reading_count ELSE 0 END), 0) FROM {_C53}",
    ),
    Case(
        "difference-subtract",
        "weather",
        "difference",
        "Subtract the total adjustment cents of Drift checks from the total adjustment cents of Leak "
        "checks. What is the result?",
        "",
        f"SELECT COALESCE(SUM(CASE WHEN diagnosis_code = 'W' THEN adjustment_cents ELSE 0 END), 0) - "
        f"COALESCE(SUM(CASE WHEN diagnosis_code = 'D' THEN adjustment_cents ELSE 0 END), 0) FROM {_C53}",
    ),
    Case(
        "other-than",
        "weather",
        "negation the scan reads",
        "How many checks were done somewhere other than Ridge?",
        "",
        f"SELECT COUNT(*) FROM {_C53} WHERE network_name <> 'Ridge'",
    ),
    Case(
        "composition",
        "weather",
        "exclusion and condition",
        "How many checks are there, excluding those with a reading count under 10, if they are "
        "marked exact hold?",
        "",
        f"SELECT COUNT(*) FROM {_C53} WHERE reading_count >= 10 AND exact_hold = 1",
    ),
    Case(
        "composition-universal",
        "weather",
        "universal and other",
        "How many weather stations had every one of their checks diagnosed as Passed, with no check "
        "of any other diagnosis?",
        "",
        f"SELECT COUNT(*) FROM (SELECT station_id FROM {_C53} GROUP BY station_id HAVING "
        "SUM(diagnosis_code <> 'V') = 0)",
    ),
)
BY_KEY = {c.key: c for c in CASES}
# (plans listed, exact, operators, consumed words) of each question.
RECORDED: dict[str, tuple[int, int, tuple[str, ...], tuple[str, ...]]] = {
    "occurrence-more": (1, 1, ("occurrence",), ("more", "than", "once")),
    "occurrence-exactly": (1, 1, ("occurrence",), ("exactly", "once")),
    "occurrence-bare": (2, 1, ("occurrence",), ("twice",)),
    "universal-every": (1, 1, ("universal",), ("every", "passed")),
    "universal-only": (2, 1, ("universal",), ("only", "completed")),
    "universal-all": (2, 1, ("universal",), ("all", "pulley")),
    "negation-never": (1, 1, ("negation",), ("never", "ridge")),
    "negation-neither": (1, 1, ("negation",), ("neither", "drift", "nor", "leak")),
    "exclusion-rows": (
        1,
        1,
        ("exclusion",),
        ("excluding", "those", "with", "a", "reading count", "under", "10"),
    ),
    "exclusion-unless": (1, 1, ("exclusion",), ("unless", "they", "are", "flagged", "exact hold")),
    "exclusion-entities": (
        1,
        1,
        ("exclusion",),
        ("leave", "out", "every", "work order", "that", "has", "any", "cancelled", "operation"),
    ),
    "condition-only-if": (1, 1, ("condition",), ("if", "exact hold")),
    "sign-ignoring": (1, 1, ("sign",), ()),
    "difference-less": (1, 1, ("difference",), ("less",)),
    "difference-subtract": (1, 1, ("difference",), ("subtract", "from")),
    "other-than": (1, 1, (), ()),
    "composition": (
        1,
        1,
        ("exclusion", "condition"),
        ("excluding", "those", "with", "a", "reading count", "under", "10", "if", "exact hold"),
    ),
    "composition-universal": (
        1,
        1,
        ("universal", "other"),
        ("every", "passed", "with", "no", "check", "of", "any", "other", "diagnosis"),
    ),
}

# An operator word whose operand is not read in full, or beside a word no operator reads.
BLOCKED = (
    ("weather", "How many stations had a Drift check more than once a week?"),
    ("weather", "How many stations never missed a Passed check?"),
    ("weather", "How many stations had only one Passed check?"),
    ("weather", "How many stations had not all checks Passed?"),
    ("weather", "How many checks had less readings than 50?"),
    ("weather", "How many stations had every second check Passed?"),
    ("weather", "How many checks were excluded from the Dune network?"),
    ("weather", "How many stations had a Leak check exactly once per month?"),
    ("weather", "How many stations were visited more than once?"),
    ("weather", "How many stations had a Drift check, not counting 2025?"),
    ("weather", "How many checks are there, excluding those with an average reading count under 10?"),
    ("textile", "Count the bleaching treatments unless the treatment was on hold at the Amber dye house."),
    ("maintenance", "How many work orders were Started more than once on the same day?"),
)


@cache
def judged(case: Case) -> tuple[int, int]:
    """(plans listed, exact) of one question against the query written for it."""
    r = RELEASES[case.release]
    found = span_evidence_operator_choice.read(case.question, r).choice
    agree = [True] * len(found.options)
    for seed in SEEDS:
        details, parents = population(case, seed)
        want = int(run(case.reference, r, details, parents))  # type: ignore[call-overload]
        for i, option in enumerate(found.options):
            agree[i] = agree[i] and execute(option.sql, r, details, parents) == want
    return len(agree), sum(agree)


@pytest.mark.parametrize("case", CASES, ids=[c.key for c in CASES])
def test_an_operator_word_lists_plans_and_one_is_exact(case: Case) -> None:
    r = RELEASES[case.release]
    found = span_evidence_operator_choice.read(case.question, r)
    listed, exact = judged(case)
    assert found.choice.stage == "candidates" and exact >= 1, (case.key, found.why)
    assert (listed, exact, found.operators, found.words) == RECORDED[case.key]


@pytest.mark.parametrize("case", CASES, ids=[c.key for c in CASES])
def test_every_plan_records_the_reading_it_took_of_each_operator(case: Case) -> None:
    found = span_evidence_operator_choice.read(case.question, RELEASES[case.release])
    assert len(found.readings) == len(found.choice.options)
    assert all(len(texts) == len(found.operators) for texts in found.readings)
    assert len(set(found.readings)) == len(found.readings) or len(found.readings) == 1
    assert len({o.text for o in found.choice.options}) == len(found.choice.options)


def test_a_word_with_two_readings_lists_one_plan_per_reading() -> None:
    case = BY_KEY["occurrence-bare"]
    found = span_evidence_operator_choice.read(case.question, RELEASES[case.release])
    assert sorted(texts[0] for texts in found.readings) == [
        "entities with at least 2 matching rows",
        "entities with exactly 2 matching rows",
    ]
    texts = sorted(o.text for o in found.choice.options)
    assert sum("is exactly 2" in text for text in texts) == 1
    assert sum("is at least 2" in text for text in texts) == 1


def test_a_universal_on_a_release_with_parent_records_lists_the_record_without_rows_too() -> None:
    case = BY_KEY["universal-only"]
    found = span_evidence_operator_choice.read(case.question, RELEASES[case.release])
    assert sorted(texts[0] for texts in found.readings) == [
        "entities whose rows all have completed, also those without any row",
        "entities whose rows all have completed, with at least one such row",
    ]


def test_an_unread_all_before_a_condition_replaces_the_candidate_readers_list() -> None:
    case = BY_KEY["universal-all"]
    r = RELEASES[case.release]
    base = span_evidence_choice.read(case.question, r)
    # The candidate reader's own list ignored "all" and held one wrong plan; the qualifier rule of
    # the guard lists nothing for it.
    assert (base.stage, base.options, base.reason) == ("empty", (), "unread qualifier:all")
    found = span_evidence_operator_choice.read(case.question, r)
    assert found.operators == ("universal",) and found.words == ("all", "pulley")
    assert found.choice.stage == "candidates" and found.choice.options


def test_two_operators_each_transform_the_plan() -> None:
    case = BY_KEY["composition"]
    found = span_evidence_operator_choice.read(case.question, RELEASES[case.release])
    assert found.operators == ("exclusion", "condition")
    (option,) = found.choice.options
    assert "reading_count is at least 10" in option.text and "exact_hold is true" in option.text


def test_a_statement_is_checked_after_every_transformation() -> None:
    case = BY_KEY["composition-universal"]
    found = span_evidence_operator_choice.read(case.question, RELEASES[case.release])
    assert set(found.operators) == {"universal", "other"}
    assert all(texts[-1] == "entities with no row outside the condition" for texts in found.readings)


# The questions of BLOCKED whose strict-path request holds a calculating branch that leaves a word
# of meaning unread, with the reason the candidate path withholds it. Each was offered as the
# strict path offers it before the fallback rule: the first and the third a choice of one plan that,
# read by hand, is the plan asked for ("exactly one Passed check", "a day with more than one Started
# operation"); the second a free plan.
WITHHELD_BLOCKED: dict[str, str] = {
    "How many stations had only one Passed check?": "fallback choice: condition:how",
    "How many stations had not all checks Passed?": "fallback plan: polarity:not",
    "How many work orders were Started more than once on the same day?": "fallback choice: condition:how",
}
# The questions of BLOCKED whose strict-path request offers a missing fact that names no fact of a
# business, with the phrases the candidate path refuses: it offers the skip alone.
MISSING_REFUSED: dict[str, str] = {
    "How many stations never missed a Passed check?": "refused: missed (no fact)",
    "How many stations were visited more than once?": "refused: visited (no fact)",
    "Count the bleaching treatments unless the treatment was on hold at the Amber dye house.": (
        "refused: unless (no fact)"
    ),
}


@pytest.mark.parametrize(("release", "question"), BLOCKED)
def test_an_operator_word_that_is_not_read_in_full_still_refuses_the_list(
    release: str, question: str
) -> None:
    r = RELEASES[release]
    found = span_evidence_operator_choice.read(question, r)
    assert not found.choice.options, (question, found.operators, found.words)
    ours = span_evidence_choice_path.request(question, r)
    theirs = span_evidence_path.request(question, r)
    withheld = span_evidence_choice_path.audit(question, r)["choice"]["withheld"]
    if question in WITHHELD_BLOCKED:
        assert span_evidence_fallback.calculating(theirs)
        assert not span_evidence_fallback.calculating(ours)
        assert withheld == WITHHELD_BLOCKED[question]
    elif question in MISSING_REFUSED:
        forms = [set(branch.get("properties", {})) for branch in theirs["response_schema"]["oneOf"]]
        assert {"missing"} in forms and not span_evidence_fallback.calculating(theirs)
        assert [set(branch.get("properties", {})) for branch in ours["response_schema"]["oneOf"]] == [
            {"skip"}
        ]
        assert withheld == "" and span_evidence_choice_path.kind(question, r) == "refused"
        assert span_evidence_choice_path.audit(question, r)["choice"]["missing"] == MISSING_REFUSED[question]
    else:
        assert ours == theirs and withheld == ""


def test_an_operator_takes_only_words_the_scan_leaves_unread() -> None:
    r = RELEASES["weather"]
    toks = tuple(lex("How many stations had a Drift check more than once?", r))
    assert find([(toks, 0, False)], frozenset(), r) == []


def test_the_candidate_readers_outcome_is_kept_where_it_is_not_empty() -> None:
    r = RELEASES["weather"]
    for question in (
        "How many checks had a diagnosis other than Passed in the Ridge network?",
        "How many stations never had a Power fault?",
    ):
        base = span_evidence_choice.read(question, r)
        assert base.stage == "strict"
        assert span_evidence_operator_choice.read(question, r).choice is base


def _reply(**obj) -> dict:
    return payload(compact(obj))


def test_the_request_lists_the_plans_in_order_and_each_choice_decides_its_own_statement() -> None:
    case = BY_KEY["occurrence-exactly"]
    r = RELEASES[case.release]
    found = span_evidence_operator_choice.read(case.question, r)
    assert span_evidence_choice_path.kind(case.question, r) == "span"
    body = span_evidence_choice_path.request(case.question, r)
    forms = body["response_schema"]["oneOf"]
    assert [sorted(f["properties"]) for f in forms] == [["choice"], ["skip"]]
    enum = forms[0]["properties"]["choice"]["enum"]
    assert enum == sorted(enum) and len(enum) == len(found.choice.options) == 1
    lines = body["messages"][-1]["content"].split("Options\n", 1)[1].split("\n\n", 1)[0].split("\n")
    assert [line.split(": ", 1)[1] for line in lines] == [o.text for o in found.choice.options]
    statements = set()
    for identity in enum:
        decided = span_evidence_choice_path.decide(case.question, _reply(choice=identity), r)
        chosen = span_evidence_choice_path.program(case.question, _reply(choice=identity), r)
        assert decided.kind == "sql" and chosen is not None
        assert chosen["roles"]["source"] == "candidates" and chosen["roles"]["exact"] == "no"
        statements.add(decided.sql)
    assert statements == {o.sql for o in found.choice.options}
    skipped = span_evidence_choice_path.decide(case.question, _reply(skip=True), r)
    assert skipped.kind != "sql" and skipped.sql is None
    audit = span_evidence_choice_path.audit(case.question, r)["choice"]
    assert audit["operators"] == list(found.operators) and audit["consumed"] == list(found.words)
    assert audit["readings"] == [list(texts) for texts in found.readings] and audit["withheld"] == ""


def test_plans_that_take_two_readings_of_an_operator_are_not_offered() -> None:
    case = BY_KEY["occurrence-bare"]
    r = RELEASES[case.release]
    found = span_evidence_operator_choice.read(case.question, r)
    # The reader lists "exactly twice" and "at least twice"; the request offers neither.
    assert len(found.choice.options) == 2 and len(set(found.readings)) == 2
    assert span_evidence_choice_path.kind(case.question, r) == "refused"
    body = span_evidence_choice_path.request(case.question, r)
    assert [sorted(f["properties"]) for f in body["response_schema"]["oneOf"]] == [["skip"]]
    for option in found.choice.options:
        identity = compose_review._identity(case.question, r, option.typed)
        decided = span_evidence_choice_path.decide(case.question, _reply(choice=identity), r)
        assert decided.kind == "invalid" and decided.sql is None
        assert span_evidence_choice_path.program(case.question, _reply(choice=identity), r) is None
    skipped = span_evidence_choice_path.decide(case.question, _reply(skip=True), r)
    assert skipped.kind == "blocked" and skipped.sql is None
    audit = span_evidence_choice_path.audit(case.question, r)["choice"]
    assert audit["operators"] == ["occurrence"] and audit["consumed"] == ["twice"]
    assert audit["withheld"] == span_evidence_choice_path.SEVERAL_READINGS


def test_more_plans_than_the_cap_offer_the_skip_alone(monkeypatch: pytest.MonkeyPatch) -> None:
    case = BY_KEY["occurrence-bare"]
    r = RELEASES[case.release]
    monkeypatch.setattr(span_evidence_choice, "MAX_CANDIDATES", 1)
    monkeypatch.setattr(span_evidence_operator_choice, "_CACHE", {})
    found = span_evidence_operator_choice.read(case.question, r)
    assert found.choice.stage == "over" and found.choice.found == 2 and not found.choice.options
    assert found.words == ("twice",)
    body = span_evidence_choice_path.request(case.question, r)
    assert [sorted(b["properties"]) for b in body["response_schema"]["oneOf"]] == [["skip"]]
    assert span_evidence_choice_path.kind(case.question, r) == "refused"
    decided = span_evidence_choice_path.decide(case.question, _reply(skip=True), r)
    assert decided.kind != "sql" and decided.sql is None
    assert span_evidence_choice_path.audit(case.question, r)["choice"]["over"] is True
