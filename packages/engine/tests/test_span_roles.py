"""Exact clause ownership, daily grain, report-only thresholds and typed day windows.

Questions are invented for QA over the synthetic release bindings, in three released domains.
Grounding, the frame, the checker, lowering, admission and the guards are the real modules;
nothing is patched. Every wrong plan below differs from a correct one in one fact (an event
association, a grain, a polarity, an operator, a sign, an endpoint, a direction), and every
such plan must be blocked; every correct form, including a safely distributed row filter, must
pass.
"""

import re
from dataclasses import replace

import pytest

from trial import span_path, stage_path
from trial.candidate_adapter import Decision
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.span_compose import compose
from trial.span_examples import (
    DAILY_ARTICLE,
    DAILY_ARTICLE_PLAN,
    DAILY_ARTICLE_WRONG,
    DAILY_SAME,
    DAILY_SAME_RIGHT,
    DAILY_SAME_TEXTS,
    DAILY_SAME_WRONG,
    DAILY_SAME_WRONG_TEXTS,
    PARENT_DAY_QUALIFIED,
    PARENT_DAY_QUALIFIED_RIGHT,
    PARENT_DAY_QUALIFIED_WRONG,
    REPORT_THRESHOLD,
    REPORT_THRESHOLD_PLAN,
    REPORT_THRESHOLD_WRONG,
    WINDOW_ABSENT,
    WINDOW_RANGES,
)
from trial.span_guard import daily, relations, violations
from trial.span_reader import obligations, reading
from trial.span_scope import equivalent
from trial.suggestion_catalog import compact
from trial.synth_check import Rejected, precheck, verify
from trial.synth_examples import BUILT, RINSED, TINTED
from trial.synth_ground import ground
from trial.synth_program import parse, render

_ADMITTED = Decision("sql", True, "0" * 64, sql="SELECT 1")


def _reply(**obj) -> dict:
    return payload(compact(obj))


def _blocked(q: str, r, plan: dict) -> bool:
    decided = span_path.guarded(q, r, _ADMITTED, dict(typed=plan))
    return decided.kind == "blocked" and decided.attempted and decided.sql is None


# 1. A daily threshold: the same events per entity and day, the report after the grouping.


def test_a_daily_threshold_binds_the_amount_to_the_same_counted_events():
    d, q = DAILY_SAME
    r = binding(d)
    found = reading(q, r)
    assert found.qualified and found.roles is not None and not found.roles.gaps
    (clause,) = found.roles.clauses
    assert clause.kind == "count" and len(clause.rows) == 1
    assert daily(stage_path._tokens(q, r))
    for plan in DAILY_SAME_RIGHT:
        assert violations(q, r, plan) == (), plan
    for plan in DAILY_SAME_WRONG:
        assert "scope" in violations(q, r, plan), plan
        assert _blocked(q, r, plan)


def test_the_daily_grain_and_report_are_verified_independently():
    d, q = DAILY_SAME
    found = reading(q, binding(d))
    assert "role:daily-grain" in obligations(found, DAILY_SAME_WRONG[2], daily=True)
    assert "role:report" in obligations(found, DAILY_SAME_WRONG[4], daily=True)
    # The same plans at entity-day grain under wording without a daily cue are another grain.
    assert "role:grain" in obligations(found, DAILY_SAME_RIGHT[0], daily=False)


def test_both_correct_written_daily_forms_verify_and_both_wrong_ones_are_refused():
    d, q = DAILY_SAME
    r = binding(d)
    g = ground(q, r)
    for text in DAILY_SAME_TEXTS:
        typed = verify(q, r, g, text)["typed"]
        assert violations(q, r, typed) == (), text
        assert any(equivalent(typed, p) for p in DAILY_SAME_RIGHT), text
    for text in DAILY_SAME_WRONG_TEXTS:
        try:
            typed = verify(q, r, g, text)["typed"]
        except Rejected:
            continue
        assert "scope" in violations(q, r, typed), text


def test_a_day_introduced_by_an_article_survives_at_daily_grain():
    d, q = DAILY_ARTICLE
    r = binding(d)
    assert violations(q, r, DAILY_ARTICLE_PLAN) == ()
    # Across all days of each station: the daily grain is missing.
    assert "scope" in violations(q, r, DAILY_ARTICLE_WRONG)


# 2. A report-only threshold: exact ownership in both directions, with polarity and sign.


def test_a_report_threshold_is_owned_by_the_report_on_every_reading():
    d, q = REPORT_THRESHOLD
    r = binding(d)
    found = reading(q, r)
    assert found.roles is not None and len(found.roles.report_bounds) == 1
    assert violations(q, r, REPORT_THRESHOLD_PLAN) == ()
    frameless = replace(found, frame=None, reason="unexplained-token")
    assert obligations(frameless, REPORT_THRESHOLD_PLAN) == ()
    for plan in REPORT_THRESHOLD_WRONG:
        assert "scope" in violations(q, r, plan), plan
        # The role proof alone (no frame reading) refuses it too.
        assert "scope" in obligations(frameless, plan), plan
        assert _blocked(q, r, plan)


def test_a_report_threshold_stays_reachable_and_its_leak_is_never_admitted_publicly():
    d, q = REPORT_THRESHOLD
    r = binding(d)
    found = compose(q, r)
    assert found.stage == "composed", found.reason
    plans = [x["typed"] for x in found.options.values()]
    assert any(equivalent(p, REPORT_THRESHOLD_PLAN) for p in plans)
    assert not any(equivalent(p, w) for p in plans for w in REPORT_THRESHOLD_WRONG)
    # Written replies: the prefilter reading is an attempt, never an answer.
    reply = _reply(plan="keep n1(cents); group entity; qualify n2(rows(p2)); report rows(p1)")
    decided = span_path.decide(q, reply, r)
    assert decided.kind != "sql" and decided.sql is None and decided.attempted
    assert span_path.program(q, reply, r) is None


# 3. Typed day windows: both endpoints, direction, strictness, inclusive starts, adjacent days.


def _offsets(plan: dict[str, object]) -> set[int]:
    """The days d = event day - anchor day the plan's single date relation admits."""
    found = relations(plan)
    assert len(found) == 1, found
    a, b, low, high = found[0]
    out = set()
    for d in range(-9, 10):
        diff = d if b == "day" else -d  # the relation bounds b - a
        if (low is None or diff >= low) and (high is None or diff <= high):
            out.add(d)
    return out


def _mutants(node: object):
    """Every plan with one day bound widened or narrowed by one, reversed, or dropped."""
    if isinstance(node, list):
        if len(node) == 3 and isinstance(node[1], list) and node[1][:1] == ["days"] and type(node[2]) is int:
            op, gap, n = node
            yield [op, gap, n - 1]
            yield [op, gap, n + 1]
            yield [op, [gap[0], gap[2], gap[1]], n]
        if node[:1] == ["and"]:
            for i, x in enumerate(node[1:], 1):
                if isinstance(x, list) and len(x) == 3 and isinstance(x[1], list) and x[1][:1] == ["days"]:
                    yield [*node[:i], *node[i + 1 :]]
        for i, x in enumerate(node):
            for m in _mutants(x):
                yield [*node[:i], m, *node[i + 1 :]]
    elif isinstance(node, dict):
        for k, v in node.items():
            for m in _mutants(v):
                yield {**node, k: m}


@pytest.mark.parametrize("d,q,text,days", WINDOW_RANGES)
def test_a_window_admits_exactly_its_written_days(d, q, text, days):
    r = binding(d)
    g = ground(q, r, windows=True)
    # Both endpoints of a two-sided window are kept, each with its own operator.
    windows = [b for b in g.bounds if b.window]
    assert len(windows) == (2 if " to n" in text else 1)
    if len(windows) == 2:
        assert (windows[0].op, windows[1].op) == ("ge", "le")
    # A time unit in a window is never a calendar-day grouping.
    assert not daily(stage_path._tokens(q, r))
    found = compose(q, r)
    assert found.stage == "composed", found.reason
    assert span_path.check(q, text, r)["verdict"] == "admitted"
    plans = [x["typed"] for x in found.options.values()]
    assert plans and all(_offsets(p) == days for p in plans)
    for plan in plans:
        assert violations(q, r, plan) == ()
        for mutant in _mutants(plan):
            if _offsets_or_none(mutant) == days:
                continue  # a redundant bound (the strict order already states it)
            assert "order" in violations(q, r, mutant), mutant


def _offsets_or_none(plan: object) -> set[int] | None:
    if not isinstance(plan, dict):
        return None
    try:
        return _offsets(plan)
    except AssertionError:
        return None


@pytest.mark.parametrize("d,q,text,days", WINDOW_RANGES)
def test_a_window_written_the_other_way_or_without_an_endpoint_is_rejected(d, q, text, days):
    r = binding(d)
    flipped = text.replace(">", "<") if ">" in text else text.replace("<", ">")
    assert span_path.check(q, flipped, r)["verdict"] != "admitted"
    if " to n" in text:
        # One endpoint dropped: its number is unused, so the meanings check rejects it.
        low_only = text.replace(" to n2", "")
        assert span_path.check(q, low_only, r)["verdict"] != "admitted"
    # The window dropped entirely: an unbounded order is a widened relation.
    unbounded = re.sub(r" within n\d( to n\d)?", "", text)
    assert unbounded != text and span_path.check(q, unbounded, r)["verdict"] != "admitted"


def test_an_absence_over_a_window_is_never_answered():
    d, q = WINDOW_ABSENT
    r = binding(d)
    assert compose(q, r).stage != "composed"
    plan = dict(
        steps=[
            ["window", ["entity"], {"v0": ["min", ["if", ["eq", "status", ["state", "D"]], "day"]]}],
            [
                "group",
                ["entity"],
                {
                    "v1": [
                        "count_if",
                        [
                            "and",
                            ["eq", "status", ["state", "W"]],
                            ["gt", "day", "v0"],
                            ["le", ["days", "v0", "day"], 3],
                        ],
                    ]
                },
            ],
            ["filter", ["eq", "v1", 0]],
        ],
        result=["distinct", "entity"],
    )
    assert violations(q, r, plan) != ()


@pytest.mark.parametrize("d,q,text,days", WINDOW_RANGES)
def test_the_default_baseline_still_rejects_every_opt_in_window(d, q, text, days):
    r = binding(d)
    try:
        assert not any(b.window for b in ground(q, r).bounds)
    except ValueError:
        pass
    with pytest.raises(ValueError):
        parse(text)
    g = ground(q, r, windows=True)
    with pytest.raises(Rejected):
        precheck(g, text)
    assert render(parse(text, windows=True)) == text


# 4. Earlier exact temporal routes stay reachable where the frame does not read the anchor.


def test_a_qualified_relation_to_the_parent_request_day_keeps_its_exact_earlier_plan():
    d, q = PARENT_DAY_QUALIFIED
    r = binding(d)
    found = reading(q, r)
    # The parent's day is read as a field, but no qualifying reading at parent grain lowers it.
    assert found.frame is None and found.basis is not None and found.qualified
    assert compose(q, r).reason == "unsupported-field:parent-day"
    assert violations(q, r, PARENT_DAY_QUALIFIED_RIGHT) == ()
    before, other = PARENT_DAY_QUALIFIED_WRONG
    assert "order" in violations(q, r, before)
    assert "scope" in violations(q, r, other)


def _compared(op: str) -> dict:
    return dict(
        steps=[
            ["group", ["entity"], {"v0": ["count_if", TINTED], "v1": ["count_if", RINSED]}],
            ["filter", [op, "v0", "v1"]],
        ],
        result=["distinct", "entity"],
    )


def test_a_comparison_written_with_a_verb_is_one_comparison():
    d, q = next((x[0], x[1]) for x in BUILT if "outnumbered" in x[1])
    r = binding(d)
    found = reading(q, r)
    assert found.roles is not None
    assert [c.kind for c in found.roles.clauses] == ["compare"]
    assert violations(q, r, _compared("gt")) == ()
    # The other direction, or a non-strict one, is another comparison.
    assert "scope" in violations(q, r, _compared("lt"))
    assert "scope" in violations(q, r, _compared("ge"))
