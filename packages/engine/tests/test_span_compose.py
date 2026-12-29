"""Composition: frame alternatives to verified plans through the unchanged synthesis chain.

Questions are invented for QA over the synthetic release bindings. Grounding,
checking, lowering, compiling, screening and admission are never patched.
"""

import pytest

from trial import span_path, synth_path
from trial.frame_cardinality import prepare, widened
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.span_compose import MAX_SHOWN, compose
from trial.span_examples import (
    ABSENT,
    ABSENT_PLAN,
    CANON_REFUSED,
    COMPARED,
    COMPARED_PLAN,
    COUNTS,
    COUNTS_FILTERED,
    COUNTS_FILTERED_PLAN,
    COUNTS_LOWER,
    COUNTS_LOWER_PLAN,
    COUNTS_PLAN,
    DAILY,
    DIFFERENCE,
    DIFFERENCE_BUILT,
    DIFFERENCE_PLAN,
    FAMILIES,
    PEAK,
    PEAK_PLAN,
    REFUSED,
    SCOPED,
    SCOPED_PLAN,
    TWO_READINGS,
)
from trial.suggestion_catalog import compact


@pytest.mark.parametrize("d,q,text,plan", FAMILIES)
def test_each_wording_composes_its_plan_among_at_most_six_verified_options(d, q, text, plan):
    r = binding(d)
    found = compose(q, r)
    assert found.stage == "composed"
    assert 1 <= len(found.options) <= MAX_SHOWN
    assert plan in [x["typed"] for x in found.options.values()]
    for identity, selected in found.options.items():
        assert identity == span_path.binding(q, r, selected["typed"])
        assert selected["sql"] == widened(selected["typed"], r)
        assert selected["explanation"] == prepare(selected["typed"], r).explanation
    admitted = [p for p, verdict in found.candidates if verdict == "admitted"]
    assert admitted and all(v == "admitted" or v.startswith("rejected at ") for _, v in found.candidates)


@pytest.mark.parametrize("d,q,text,plan", FAMILIES)
def test_the_written_program_of_each_wording_is_admitted_with_its_plan(d, q, text, plan):
    found = span_path.check(q, text, binding(d))
    assert found["verdict"] == "admitted" and found["typed"] == plan


def test_every_wording_of_one_family_reaches_the_same_plan():
    for family, plan in (
        (PEAK, PEAK_PLAN),
        (SCOPED, SCOPED_PLAN),
        (COMPARED, COMPARED_PLAN),
        (ABSENT, ABSENT_PLAN),
        (DIFFERENCE, DIFFERENCE_PLAN),
        (COUNTS, COUNTS_PLAN),
    ):
        # Structural equality: every field, independent of key insertion order.
        plans = [span_path.check(q, text, binding(d)).get("typed") for d, q, text in family]
        assert plans == [plan] * len(family)


@pytest.mark.parametrize("d,q,text", COUNTS)
def test_a_count_compared_with_a_count_composes_the_comparison_only(d, q, text):
    found = compose(q, binding(d))
    assert found.stage == "composed"
    assert [x["typed"] for x in found.options.values()] == [COUNTS_PLAN]


@pytest.mark.parametrize(
    "item,plan", [(COUNTS_LOWER, COUNTS_LOWER_PLAN), (COUNTS_FILTERED, COUNTS_FILTERED_PLAN)]
)
def test_a_count_comparison_composes_its_direction_and_conditions(item, plan):
    d, q, text = item
    r = binding(d)
    found = compose(q, r)
    assert found.stage == "composed" and [x["typed"] for x in found.options.values()] == [plan]
    checked = span_path.check(q, text, r)
    assert checked["verdict"] == "admitted" and checked["typed"] == plan and checked["exact"]
    # The opposite direction is refused by the wording check of the canonical comparison.
    flipped = text.replace("<", ">") if "<" in text else text.replace(">", "<")
    assert span_path.check(q, flipped, r)["verdict"] == "rejected at wording"


@pytest.mark.parametrize("d,q,text,plan", FAMILIES)
def test_one_locked_reading_is_claimed_exact_only_when_it_is_the_only_one(d, q, text, plan):
    found = span_path.check(q, text, binding(d))
    assert found["exact"] is True and found["readings"] == 1


def test_two_plausible_readings_are_never_both_claimed_exact():
    d, q = TWO_READINGS
    r = binding(d)
    for text in ("report rows(p1)-rows(p2 and p3)", "report rows(p1 and p3)-rows(p2 and p3)"):
        found = span_path.check(q, text, r)
        assert found["verdict"] == "admitted" and found["exact"] is False and found["readings"] == 2


def test_a_program_the_chain_admits_but_a_guard_refuses_is_named():
    # Counting stations whose day had 2 Drift checks across all stations: the daily guard refuses
    # it, and so does the scope proof, since the question's own reading (one entity on one day)
    # is a different grain. No other obligation is named.
    d, q = DAILY[0]
    found = span_path.check(q, "group day; qualify n1(rows(p1)); report distinct(entity)", binding(d))
    assert found["verdict"] == "rejected at guard" and "typed" not in found
    assert found["guard"][0] == "daily" and "scope" in found["guard"]
    assert set(found["guard"]) <= {"daily", "scope", "role:grain"}
    # The question's own daily reading is admitted by the same check.
    right = span_path.check(q, "group entity+day; qualify n1(rows(p1)); report distinct(entity)", binding(d))
    assert right["verdict"] == "admitted"


@pytest.mark.parametrize("d,q", CANON_REFUSED)
def test_an_unordered_difference_composes_nothing(d, q):
    found = compose(q, binding(d))
    assert found.stage == "canonical" and not found.options


def test_the_builder_wording_of_the_difference_is_the_same_plan():
    # Checked by the synthesis chain alone, independent of any route.
    found = synth_path.check(DIFFERENCE_BUILT, "report rows(p1 and p3)-rows(p2 and p3)", binding(51))
    assert found["verdict"] == "admitted" and found["typed"] == DIFFERENCE_PLAN


@pytest.mark.parametrize(
    "d,q,text,stage",
    [
        # Unit confusion: the question counts rows, the program sums cents.
        (51, DIFFERENCE[0][1], "report sum(cents,p1 and p3)-sum(cents,p2 and p3)", "unit"),
        # Unit confusion: the question counts batches, the program counts treatments.
        (51, COMPARED[0][1], "group entity; qualify n1(rows(p1)) and rows(p2)>rows(p3); report rows", "unit"),
        # A dropped clause leaves a released value unused.
        (
            53,
            PEAK[0][1],
            "group entity; qualify n1(rows(p1)) and any(p2 and p3); report max(sum(cents))",
            "meanings",
        ),
        # A written count bounds rows, never a sum of cents.
        (
            51,
            SCOPED[0][1],
            "group entity; qualify n1(sum(cents,p1)); report sum(cents,p2)-sum(cents,p3)",
            "meanings",
        ),
        # "more A than B" is strict and A > B.
        (
            51,
            COMPARED[0][1],
            "group entity; qualify n1(rows(p1)) and rows(p2)>=rows(p3); report groups",
            "wording",
        ),
        (
            51,
            COMPARED[0][1],
            "group entity; qualify n1(rows(p1)) and rows(p3)>rows(p2); report groups",
            "wording",
        ),
        # A peak is never a total.
        (
            53,
            PEAK[0][1],
            "group entity; qualify n1(rows(p1)) and any(p2 and p3) and any(p4 and p5); report sum(cents)",
            "wording",
        ),
        # Zero qualifying rows of a parent may never become a row filter.
        (
            52,
            ABSENT[0][1],
            "keep not p2; group entity; qualify p1 and n1(rows(p3)) and any(p4 and p5); report groups",
            "obligation",
        ),
    ],
)
def test_wrong_programs_fail_a_named_check(d, q, text, stage):
    assert span_path.check(q, text, binding(d))["verdict"] == "rejected at " + stage


@pytest.mark.parametrize(
    "d,q,text",
    [
        # The chain cannot bind the order of a subtraction, the frame does: "fewer A than B" is B - A.
        (51, DIFFERENCE[1][1], "report rows(p1 and p3)-rows(p2 and p3)"),
        # A modifier after a finite verb applies to both operands, never to the second only.
        (51, DIFFERENCE[0][1], "report rows(p1)-rows(p2 and p3)"),
    ],
)
def test_a_program_the_frame_does_not_derive_is_rejected_at_frame(d, q, text):
    found = span_path.check(q, text, binding(d))
    assert found["verdict"] == "rejected at frame" and "typed" not in found


def test_scoped_totals_subtracted_in_reverse_are_rejected_at_the_scope_guard():
    # The scoped totals are subtracted in the order written. The reversed subtraction is a
    # grouped plan with a normal form, so the structural proof against the frame's own readings
    # rejects it before the frame comparison: the exact diagnostic is the scope obligation.
    d, q = SCOPED[0][0], SCOPED[0][1]
    r = binding(d)
    text = "group entity; qualify n1(rows(p1)); report sum(cents,p3)-sum(cents,p2)"
    found = span_path.check(q, text, r)
    assert found["verdict"] == "rejected at guard" and "typed" not in found
    assert "scope" in found["guard"]
    # The correct order is admitted by the same check, so the rejection is the order alone.
    assert span_path.check(q, SCOPED[0][2], r)["verdict"] == "admitted"
    # On the public wire the written program is an attempt, never an answer or a reviewed plan.
    reply = payload(compact(dict(plan=text)))
    decided = span_path.decide(q, reply, r)
    assert decided.kind != "sql" and decided.sql is None and decided.attempted
    assert span_path.program(q, reply, r) is None


@pytest.mark.parametrize("d,q", REFUSED)
def test_refused_wording_composes_nothing(d, q):
    found = compose(q, binding(d))
    assert found.stage in ("canonical", "ground", "frame") and not found.options


def test_two_readings_stay_visible_as_two_options():
    d, q = TWO_READINGS
    found = compose(q, binding(d))
    assert found.stage == "composed" and len(found.options) == 2
