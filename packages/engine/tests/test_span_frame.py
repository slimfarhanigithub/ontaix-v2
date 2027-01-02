"""The typed clause frame: spans, roles, bindings and complete coverage. No model or data.

Questions are invented for QA over the synthetic release bindings. Grounding
and the frame reader are the real modules; nothing is patched.
"""

import pytest

from trial.portable_fixtures import binding
from trial.span_canon import canonical
from trial.span_compose import programs
from trial.span_examples import (
    ABSENT,
    COMPARED,
    COUNTS,
    COUNTS_FILTERED,
    COUNTS_LOWER,
    DIFFERENCE,
    FAMILIES,
    PEAK,
    REFUSED,
    SCOPED,
    TWO_READINGS,
)
from trial.span_frame import ROLES, Shared, head_at, read, render
from trial.span_frame import Test as FrameTest
from trial.synth_ground import ground, head
from trial.synth_program import parse
from trial.synth_program import render as canonical_text


def _read(d: int, q: str):
    canon = canonical(q)
    g = ground(canon.question, binding(d))
    return g, read(g, canon)


@pytest.mark.parametrize("d,q,text,plan", FAMILIES)
def test_every_token_is_in_exactly_one_typed_span(d, q, text, plan):
    g, frame = _read(d, q)
    at = 0
    for s in frame.spans:
        assert s.start == at and s.end > s.start and s.role in ROLES and s.evidence
        at = s.end
    assert at == len(g.tokens)
    # Exactly one head; a grouped frame has exactly one population and at least one condition.
    roles = [s.role for s in frame.spans]
    assert roles.count("head") == 1
    if frame.grouped:
        assert roles.count("population") == 1 and "condition" in roles


@pytest.mark.parametrize("d,q,text,plan", FAMILIES)
def test_the_frame_derives_the_program_written_from_the_wording(d, q, text, plan):
    _, frame = _read(d, q)
    derived = [canonical_text(parse(x)) for x in programs(frame)]
    assert canonical_text(parse(text)) in derived
    assert render(frame) == render(_read(d, q)[1])


def test_head_cue_is_read_as_the_shared_head():
    for d, q, _, _ in FAMILIES:
        g, _ = _read(d, q)
        c0, c1, noun = head_at(g)
        assert c0 < c1 <= noun
        # The frame's head position names the unit the shared head reader returns.
        assert head(g) in ("rows", "cents", "entities")


def test_peak_frame_binds_each_clause_to_its_own_test():
    d, q, _ = PEAK[0]
    _, frame = _read(d, q)
    assert frame.grouped and frame.unit == "cents" and frame.report == "peak" and frame.peak == "max"
    assert frame.tests == (
        FrameTest("count", ("n1(rows(p1))",)),
        FrameTest("exists", ("any(p2 and p3)",)),
        FrameTest("exists", ("any(p4 and p5)",)),
    )


def test_a_population_clause_before_the_measure_is_the_same_population():
    frames = [_read(d, q)[1] for d, q, _ in PEAK]
    assert len({f.tests for f in frames}) == 1 and len({f.report for f in frames}) == 1


def test_scoped_difference_frames_keep_each_operand_local():
    _, first = _read(*SCOPED[0][:2])
    assert first.report == "difference" and first.left == ("p2",) and first.right == ("p3",)
    assert first.tests == (FrameTest("count", ("n1(rows(p1))",)),)
    _, later = _read(*SCOPED[2][:2])
    assert later.left == ("p1",) and later.right == ("p2",) and not later.reverse


def test_a_comparison_clause_is_one_test_beside_the_other_conditions():
    for d, q, _ in COMPARED:
        _, frame = _read(d, q)
        assert frame.report == "groups" and frame.unit == "entities"
        assert frame.tests == (
            FrameTest("count", ("n1(rows(p1))",)),
            FrameTest("compare", ("rows(p2)>rows(p3)",)),
        )


def test_absence_is_a_whole_entity_test_with_its_parent_region():
    for d, q, _ in ABSENT:
        _, frame = _read(d, q)
        assert frame.tests == (
            FrameTest("region", ("p1",)),
            FrameTest("absent", ("none(p2)",)),
            FrameTest("count", ("n1(rows(p3))",)),
            FrameTest("exists", ("any(p4 and p5)",)),
        )
        assert [s.role for s in frame.spans if s.role == "scope"] == ["scope"]


def test_a_modifier_after_a_finite_verb_is_shared_and_its_reading_is_fixed():
    _, frame = _read(*DIFFERENCE[0][:2])
    assert not frame.grouped and frame.report == "difference" and not frame.reverse
    assert frame.left == ("p1",) and frame.right == ("p2",)
    assert frame.shared == (Shared("p3", ("both",)),)


def test_fewer_reverses_the_operands_and_nothing_else():
    _, frame = _read(*DIFFERENCE[1][:2])
    assert frame.reverse and frame.left == ("p1",) and frame.right == ("p2",)
    assert programs(frame) == ["report rows(p2 and p3)-rows(p1 and p3)"]


def test_a_modifier_after_a_participle_keeps_both_readings():
    _, frame = _read(*TWO_READINGS)
    assert frame.shared == (Shared("p3", ("right", "both")),)
    assert programs(frame) == ["report rows(p1)-rows(p2 and p3)", "report rows(p1 and p3)-rows(p2 and p3)"]


def test_a_count_comparison_keeps_its_direction_and_its_other_conditions():
    d, q, _ = COUNTS_LOWER
    _, frame = _read(d, q)
    assert frame.report == "groups" and frame.tests == (FrameTest("compare", ("rows(p1)<rows(p2)",)),)
    d, q, _ = COUNTS_FILTERED
    _, frame = _read(d, q)
    assert frame.tests == (
        FrameTest("count", ("n1(rows(p1))",)),
        FrameTest("compare", ("rows(p2)>rows(p3)",)),
    )


def test_a_count_comparison_is_never_read_as_a_difference():
    # "counts" requires exactly one comparison test; a canonical difference requires a subtraction.
    d, q, _ = COUNTS[1]
    canon = canonical(q)
    assert canon.rule == "counts" and not canon.reverse
    frame = read(ground(canon.question, binding(d)), canon)
    assert frame.report != "difference" and not frame.reverse


def test_a_count_compared_with_a_count_is_one_comparison_test():
    # The canonical "more A than B" of "the count of A exceeded the count of B".
    for d, q, _ in COUNTS[1:]:
        _, frame = _read(d, q)
        assert frame.report == "groups" and frame.tests == (FrameTest("compare", ("rows(p1)>rows(p2)",)),)


@pytest.mark.parametrize("d,q", REFUSED)
def test_wording_the_frame_cannot_explain_raises(d, q):
    canon = canonical(q)
    g = ground(canon.question, binding(d))
    with pytest.raises(ValueError):
        read(g, canon)


def test_a_canonical_difference_must_be_read_as_a_difference():
    # The rewritten "minus" is consumed only by a difference of the head.
    q = "How many more Tinted treatments than Rinsed treatments were recorded at Amber?"
    canon = canonical(q)
    g = ground(canon.question, binding(51))
    assert read(g, canon).report == "difference"
