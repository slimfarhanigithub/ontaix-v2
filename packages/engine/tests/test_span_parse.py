"""The bounded phrase parser: typed readings shared by composition and by approval.

Questions are invented for QA over the synthetic release bindings, in three released domains.
Grounding, the reader, the frame, the checker, lowering, admission and the guards are the real
modules; nothing is patched. Where a test removes the frame from a reading, it shows that the
parser's readings alone (built from the question, never from a candidate) decide.
"""

import re
from dataclasses import replace

import pytest

from trial import span_gaps, span_parse, span_path, stage_path
from trial.candidate_adapter import Decision
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.span_compose import compose
from trial.span_examples import (
    DAILY,
    DAILY_ARTICLE,
    DAILY_ARTICLE_PLAN,
    DAILY_SAME,
    DAILY_SAME_RIGHT,
    DAILY_SAME_WRONG,
    ENDPOINT_RANGES,
    ENDPOINT_REFUSED,
    NEGATED_PLACE,
    PARENT_DAY_BOUNDED,
    QUALIFIER_THRESHOLD,
    REFUSED,
    RIDGE,
    leak_count,
    parent_day_bounded,
)
from trial.span_guard import daily, relations, violations
from trial.span_reader import Clause, obligations, reading
from trial.span_scope import equivalent
from trial.suggestion_catalog import compact
from trial.synth_examples import BASIN, CANCELLED
from trial.synth_ground import ground

_ADMITTED = Decision("sql", True, "0" * 64, sql="SELECT 1")


def _blocked(q: str, r, plan: dict) -> bool:
    decided = span_path.guarded(q, r, _ADMITTED, dict(typed=plan))
    return decided.kind == "blocked" and decided.attempted and decided.sql is None


def _frameless(q: str, r):
    found = reading(q, r)
    assert found.grounded is not None and found.roles is not None
    return replace(found, frame=None, reason="unexplained-token")


def _per_day(q: str, r) -> bool:
    return daily(stage_path._tokens(q, r))


# The parse itself: typed fragments per span, bounded combination, named refusals.


def test_a_daily_question_is_parsed_into_its_one_entity_day_reading():
    d, q = DAILY_SAME
    r = binding(d)
    found = reading(q, r)
    assert found.frame is None  # the frame does not state a calendar-day grouping
    parsed = span_parse.parse(found, r, _per_day(q, r))
    assert parsed.reason == "" and parsed.states <= span_parse.MAX_STATES
    text = "group entity+day; qualify n1(rows(p1 and n2(cents))); report distinct(entity)"
    assert parsed.texts == (text,)
    assert equivalent(parsed.plans[0], DAILY_SAME_RIGHT[0])
    # Every span has its typed fragment with offsets, and the report span is last.
    assert [s[0].role for s in parsed.spans] == ["condition", "report"]
    assert all(f.start < f.end for s in parsed.spans for f in s)


def test_an_amount_without_a_total_word_keeps_both_readings_and_dedups_none():
    d = 53
    # An amount with no event subject and no total word: a total or one row, both kept.
    q = "How many weather stations with an adjustment above 100 cents had at least 2 Drift checks?"
    r = binding(d)
    parsed = span_parse.parse(_frameless(q, r), r)
    assert parsed.reason == "" and len(parsed.texts) == 2
    assert not equivalent(parsed.plans[0], parsed.plans[1])
    # An existential article over an event fixes the per-event reading: one meaning only.
    q = "How many weather stations with a Leak check costing more than 100 cents had at least 2 Drift checks?"
    parsed = span_parse.parse(_frameless(q, r), r)
    assert parsed.reason == "" and len(parsed.texts) == 1 and "any(" in parsed.texts[0]


def test_the_combination_is_bounded_and_refused_beyond_its_bound():
    d, q = DAILY_SAME
    r = binding(d)
    found = reading(q, r)
    assert found.roles is not None
    (clause,) = found.roles.clauses
    # Seven ambiguous amount clauses would be 128 combinations: refused before any is checked.
    amount = Clause(clause.start, clause.end, "amount", clause.values, clause.rows)
    many = replace(found.roles, clauses=(amount,) * 7)
    parsed = span_parse.parse(replace(found, roles=many), r, True)
    assert parsed.reason == "too-many-states" and parsed.states > span_parse.MAX_STATES
    assert parsed.texts == () and parsed.plans == ()


@pytest.mark.parametrize("d,q", REFUSED)
def test_wording_the_frame_refuses_is_not_guessed_by_the_parser(d, q):
    r = binding(d)
    found = reading(q, r)
    parsed = span_parse.parse(found, r, _per_day(q, r))
    assert parsed.texts == () and parsed.reason
    found_c = compose(q, r)
    assert found_c.stage in ("canonical", "ground", "frame") and not found_c.options


# 1. Exact ownership through the shared readings: both directions of a per-event bound.


@pytest.mark.parametrize("d,q,right,prefilter", QUALIFIER_THRESHOLD)
def test_a_qualifier_number_never_restricts_the_report_on_either_proof(d, q, right, prefilter):
    r = binding(d)
    assert violations(q, r, right) == ()
    assert "scope" in violations(q, r, prefilter) and _blocked(q, r, prefilter)
    # The parser's readings alone (the frame removed) separate them exactly.
    frameless = _frameless(q, r)
    parsed = span_parse.parse(frameless, r)
    assert parsed.reason == "" and any(equivalent(p, right) for p in parsed.plans)
    assert not any(equivalent(p, prefilter) for p in parsed.plans)
    # And the fallback role proof names the leak in this direction too.
    assert "role:qualify-number-leak" in obligations(frameless, prefilter)
    assert obligations(frameless, right) == ()


def test_a_negation_before_a_preposition_keeps_its_polarity():
    d, q = NEGATED_PLACE
    r = binding(d)
    negative = leak_count(["not", RIDGE])
    positive = leak_count(RIDGE)
    assert violations(q, r, negative) == ()
    assert "scope" in violations(q, r, positive)
    frameless = _frameless(q, r)
    assert obligations(frameless, negative) == ()
    assert "scope" in obligations(frameless, positive)
    parsed = span_parse.parse(frameless, r)
    assert any(equivalent(p, negative) for p in parsed.plans)
    assert not any(equivalent(p, positive) for p in parsed.plans)


def test_parents_without_children_are_kept_where_zero_matches_qualify():
    d = 52
    q = "How many work orders in Basin had no Cancelled operation?"
    r = binding(d)
    parent = dict(
        grain="parent",
        rollup={"v0": ["count_if", CANCELLED]},
        steps=[["filter", ["and", BASIN, ["eq", "v0", 0]]]],
        result=["count"],
    )
    detail = dict(
        grain="detail",
        steps=[
            ["filter", BASIN],
            ["group", ["entity"], {"v0": ["count_if", CANCELLED]}],
            ["filter", ["eq", "v0", 0]],
        ],
        result=["distinct", "entity"],
    )
    assert violations(q, r, parent) == ()
    # Only parents with some child row survive the detail grouping: the absence loses parents.
    assert "scope" in violations(q, r, detail) and _blocked(q, r, detail)


def test_daily_forms_are_proven_against_the_parsed_reading():
    d, q = DAILY_SAME
    r = binding(d)
    for plan in DAILY_SAME_RIGHT:
        assert violations(q, r, plan) == ()
    for plan in DAILY_SAME_WRONG:
        assert "scope" in violations(q, r, plan) and _blocked(q, r, plan)
    d, q = DAILY_ARTICLE
    assert violations(q, binding(d), DAILY_ARTICLE_PLAN) == ()


def test_the_daily_reading_is_composed_and_reachable_publicly():
    d, q = DAILY_SAME
    r = binding(d)
    found = compose(q, r)
    assert found.stage == "composed", found.reason
    plans = [x["typed"] for x in found.options.values()]
    assert plans and all(any(equivalent(p, right) for right in DAILY_SAME_RIGHT) for p in plans)
    assert span_path.audit(q, r)["parsed"]["readings"]
    # Malformed, incomplete and wrong replies are never answers.
    for reply in (
        "not json",
        payload(compact(dict(choice="0" * 16))),
        payload(compact(dict(plan="group entity; qualify n1(rows(p1)); report groups"))),
        payload(compact(dict(report="rows"))),
        payload(compact(dict())),
    ):
        decided = span_path.decide(q, reply, r)
        assert decided.kind != "sql" and decided.sql is None
        assert span_path.program(q, reply, r) is None


def test_the_daily_question_with_another_wording_is_read_the_same():
    d, q = DAILY[0]
    r = binding(d)
    parsed = span_parse.parse(reading(q, r), r, _per_day(q, r))
    assert parsed.texts == ("group entity+day; qualify n1(rows(p1)); report distinct(entity)",)


# 2. Explicit endpoint modifiers of a day range.


def _offsets(plan: dict[str, object]) -> set[int]:
    (rel,) = relations(plan)
    _, b, low, high = rel
    out = set()
    for d in range(-9, 10):
        diff = d if b == "day" else -d
        if (low is None or diff >= low) and (high is None or diff <= high):
            out.add(d)
    return out


@pytest.mark.parametrize("d,q,text,days", ENDPOINT_RANGES)
def test_an_endpoint_modifier_restates_its_range_and_is_never_a_missing_fact(d, q, text, days):
    r = binding(d)
    g = ground(q, r, windows=True)
    assert [b.op for b in g.bounds if b.window] == ["ge", "le"]
    assert not daily(stage_path._tokens(q, r))
    modifiers = {"inclusive", "inclusively", "endpoints", "included"}
    assert not any(set(f.split()) & modifiers for f in span_gaps.missing(q, r))
    found = compose(q, r)
    assert found.stage == "composed", found.reason
    assert span_path.check(q, text, r)["verdict"] == "admitted"
    plans = [x["typed"] for x in found.options.values()]
    assert plans and all(_offsets(p) == days for p in plans)
    for plan in plans:
        assert violations(q, r, plan) == ()
    # A dropped window and a dropped endpoint are still rejected.
    assert span_path.check(q, re.sub(r" within n\d( to n\d)?", "", text), r)["verdict"] != "admitted"
    assert span_path.check(q, text.replace(" to n2", ""), r)["verdict"] != "admitted"


@pytest.mark.parametrize("d,q,text,days", ENDPOINT_RANGES)
def test_the_default_grounding_still_refuses_the_endpoint_modifier(d, q, text, days):
    r = binding(d)
    try:
        g = ground(q, r)
    except ValueError:
        return
    assert not any(b.window for b in g.bounds) and g.restated == ()


@pytest.mark.parametrize("d,q", ENDPOINT_REFUSED)
def test_an_endpoint_modifier_without_its_range_composes_nothing(d, q):
    r = binding(d)
    with pytest.raises(ValueError):
        ground(q, r, windows=True)
    assert not compose(q, r).options


# 3. A clause relative to the parent's own request day, plain and bounded.


def test_a_bounded_relation_to_the_parent_request_day_is_proven_with_its_endpoints():
    d, q = PARENT_DAY_BOUNDED
    r = binding(d)
    found = reading(q, r)
    assert found.frame is None and found.basis is not None and found.qualified
    assert violations(q, r, parent_day_bounded(3)) == ()
    for high in (2, 4):
        assert "order" in violations(q, r, parent_day_bounded(high))
