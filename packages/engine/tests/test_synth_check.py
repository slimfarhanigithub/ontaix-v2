"""Synthesized programs over the synthetic release bindings. No model, database or holdout text.

Every question and expected plan comes from trial.synth_examples, written from
the wording. Each admitted program must lower to exactly that plan, compile
with the released compiler, pass the shared screen and the shared admission.
Where the stage path also reads the question, the plan must equal one of its
independently verified readings.
"""

import pytest

from trial import compose_review, stage_compiler, synth_path
from trial.frame_cardinality import prepare, widened
from trial.framework_compare import payload
from trial.portable_admission import assess, screen
from trial.portable_fixtures import binding
from trial.suggestion_catalog import compact
from trial.synth_examples import ADMITTED, AFTER_FIRST, AMBIGUOUS, EQUIVALENT, REJECTED
from trial.synth_ground import ground, head, known, unknown_spans
from trial.synth_lower import lower
from trial.synth_program import parse


@pytest.mark.parametrize("d,q,text,plan,cross", ADMITTED)
def test_admitted_programs_lower_to_the_written_plan(d, q, text, plan, cross):
    r = binding(d)
    found = synth_path.check(q, text, r)
    assert found["verdict"] == "admitted", found
    assert found["typed"] == plan
    assert found["explanation"] == prepare(plan, r).explanation
    sql = widened(plan, r)
    assert found["sql"] == sql and screen(sql, r) is None
    wire = payload(compact(dict(answerable=True, sql=sql, missing=[])))
    assert assess(dict(arm="native", question=q, skip=None), wire, None, r).kind == "sql"
    assert found["roles"]["program"] == text
    assert found["roles"]["binding"] == compose_review._identity(q, r, plan)
    assert "SELECT " not in compact(found["roles"])


@pytest.mark.parametrize("d,q,text,plan,cross", [x for x in ADMITTED if x[4]])
def test_synthesized_plans_equal_verified_stage_readings(d, q, text, plan, cross):
    readings = [x["typed"] for x in stage_compiler.readings(q, binding(d))]
    assert plan in readings


@pytest.mark.parametrize("d,q,text", EQUIVALENT)
def test_equivalent_forms_of_one_comparison_are_admitted(d, q, text):
    assert synth_path.check(q, text, binding(d))["verdict"] == "admitted"


def test_inclusive_temporal_order_is_written_and_unclear_order_is_refused():
    r = binding(51)
    inclusive = AFTER_FIRST.replace("happened after", "happened on or after")
    assert synth_path.check(inclusive, "report rows(p1 and day>=first(p2))", r)["verdict"] == "admitted"
    assert (
        synth_path.check(inclusive, "report rows(p1 and day>first(p2))", r)["verdict"]
        == "rejected at wording"
    )
    unclear = AFTER_FIRST.replace("happened after", "happened since")
    for text in ("report rows(p1 and day>first(p2))", "report rows(p1 and day>=first(p2))"):
        assert synth_path.check(unclear, text, r)["verdict"] == "rejected at wording"


def test_harmless_variants_are_known_and_variants_of_conditions_are_not():
    r = binding(51)
    for word in ("logging", "recording", "involving", "processes"):
        assert known(word, r), word
    for word in ("rinsing", "tinting", "fixing", "followed", "excludes", "notes", "holds", "urgent"):
        assert not known(word, r), word
    # Short words never reduce to function words.
    for word in ("thing", "seed"):
        assert not known(word, r), word
    # An unlinked inflection of a released value is never dropped as harmless.
    with pytest.raises(ValueError):
        ground("How many weather stations had drifting checks?", binding(53))


def test_a_counted_zero_is_an_equality_and_any_other_bare_number_raises():
    g = ground("How many work orders had zero Cancelled operations?", binding(52))
    (bound,) = g.bounds
    assert (bound.op, bound.value, bound.unit) == ("eq", 0, "rows")
    with pytest.raises(ValueError):
        ground("What is the total charge of work orders with 0 cents?", binding(52))


@pytest.mark.parametrize("d,q", AMBIGUOUS)
def test_ambiguous_quantities_and_signed_ranges_never_ground(d, q):
    with pytest.raises(ValueError):
        ground(q, binding(d))


def test_an_unread_quantity_is_never_a_missing_fact_but_a_fact_beside_it_still_is():
    r = binding(51)
    spans = unknown_spans("How many urgent fabric batches had a single Bleached treatment?", r)
    assert ("urgent", True) in spans and ("single", False) in spans
    assert unknown_spans(AMBIGUOUS[0][1], r) == [("single", False)]


def test_exact_single_counts_and_per_row_amounts_are_marked_in_grounding():
    (one,) = ground(ADMITTED[22][1], binding(51)).bounds
    assert (one.op, one.value, one.unit, one.each) == ("eq", 1, "rows", False)
    (each,) = ground(ADMITTED[29][1], binding(51)).bounds
    assert (each.op, each.value, each.unit, each.each) == ("gt", 100, "cents", True)
    assert ground(ADMITTED[24][1], binding(51)).dedup == "entities"


@pytest.mark.parametrize("d,q,text,stage", REJECTED)
def test_each_failure_is_named_and_never_admitted(d, q, text, stage):
    found = synth_path.check(q, text, binding(d))
    assert found["verdict"] == "rejected at " + stage, found
    assert "typed" not in found and "sql" not in found


def test_verdicts_are_deterministic():
    d, q, text, _, _ = ADMITTED[7]
    assert synth_path.check(q, text, binding(d)) == synth_path.check(q, text, binding(d))


def test_meanings_carry_comparators_and_units_from_the_wording():
    g = ground(ADMITTED[6][1], binding(53))
    (drift,) = g.values
    (bound,) = g.bounds
    assert drift.key == "p1" and drift.kind == "state" and drift.test == ["eq", "status", ["state", "D"]]
    assert (bound.key, bound.op, bound.value, bound.unit) == ("n1", "ge", 2, "rows")
    assert head(g) == "cents"
    parent = ground(ADMITTED[11][1], binding(52))
    assert [v.kind for v in parent.values] == ["region", "state"]


@pytest.mark.parametrize(
    "d,q",
    [
        # An unreleased qualifier may be a missing fact.
        (52, "How many urgent work orders had a Cancelled operation?"),
        # An average is not a released operation.
        (51, "What is the average dye cost of Tinted treatments?"),
        # A number without a comparator.
        (51, "How many fabric batches had 2 Tinted treatments?"),
        # A number whose unit the wording does not name.
        (51, "How many fabric batches had a treatment with a negative value?"),
        # Notes are not grounded by this path.
        (51, "How many treatments had a colour note?"),
    ],
)
def test_unexpressible_wording_is_never_grounded(d, q):
    with pytest.raises(ValueError):
        ground(q, binding(d))
    assert synth_path.check(q, "report rows", binding(d))["verdict"] == "ungrounded"


def test_a_zero_test_after_a_row_filter_is_not_lowered_on_an_event_release():
    q = ADMITTED[0][1]
    g = ground(q, binding(51))
    with pytest.raises(ValueError):
        lower(g, parse("keep p1; group entity; qualify none(p2); report groups"), False)
    # Without the earlier filter every visible batch is enumerated.
    plan = lower(g, parse("group entity; qualify none(p2) and any(p1); report groups"), False)
    assert plan["steps"][0][0] == "group"


def test_parent_terms_are_lowered_only_at_parent_grain():
    g = ground(ADMITTED[1][1], binding(51))
    for text in (
        "group entity; qualify n1(rows(p1)); report budget",
        "group entity; qualify n1(rows(p1)) and sum(cents)>budget; report groups",
        "rank first; report sum(cents)-budget",
    ):
        with pytest.raises(ValueError):
            lower(g, parse(text), False)


def test_a_window_never_references_its_own_outputs():
    g = ground(ADMITTED[7][1], binding(53))
    with pytest.raises(ValueError):
        lower(g, parse("keep day>first(p1 and day>first(p2)); report rows"), False)


def test_parent_regions_restrict_parents_never_rows():
    q = ADMITTED[11][1]
    g = ground(q, binding(52))
    plan = lower(g, parse("keep p1; group entity; qualify none(p2); report groups"), True)
    assert plan == ADMITTED[11][3]


def test_rows_kept_before_a_parent_count_require_one_such_row():
    q = ADMITTED[2][1]
    g = ground(q, binding(52))
    plan = lower(g, parse("keep p1; group entity; report budget"), True)
    assert plan == dict(
        grain="parent",
        before=[["filter", ["eq", "status", ["state", "K"]]]],
        rollup={"v0": ["count"]},
        steps=[["filter", ["ge", "v0", 1]]],
        result=["sum", "budget"],
    )
