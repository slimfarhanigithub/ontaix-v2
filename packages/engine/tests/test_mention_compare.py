"""Verify released operands and the precise entity-level conditions, without any service calls."""

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.mention_compare import propose
from trial.portable_fixtures import binding
from trial.related_data import bind
from trial.relation_path import _consistent
from trial.relation_program import compile_bound
from trial.relation_terms import link
from trial.role_binding import validate_filters
from trial.role_path import _normalized

EVENTS = EventRelease(
    table="memory.ops.visits",
    revision="1",
    scope="local",
    item="visit",
    entity="parcel",
    fields=(
        "visit_id",
        "parcel_id",
        "visit_day",
        "stage_code",
        "box_count",
        "fee_cents",
        "visit_note",
        "depot",
        "marked",
    ),
    states=(("Packed", "P"), ("Inspected", "I"), ("Posted", "X")),
    areas=("Lake", "Peak", "Excluded"),
    permitted_areas=("Lake", "Peak"),
    flag="marked",
    definition="marker",
)
RELATED = bind(EVENTS, "parcels", ("parcel_id", "arrival_day", "budget", "territory"), ("East", "West"), "1")


def _plan(q: str, release: Release = EVENTS):
    question = _normalized(q)
    result = propose(question, link(question, release), release)
    if result is not None:
        validate_filters(result, release)
        compile_bound(result, release)
        assert _consistent(question, result, release)
    return result


def _state(code):
    return ["eq", "status", ["state", code]]


def _counts(axis, left="P", right="I", op="gt"):
    def member(code):
        return ["distinct", ["if", _state(code), axis]] if axis else ["count_if", _state(code)]

    return [
        ["group", ["entity"], {"v0": member(left), "v1": member(right)}],
        ["filter", [op, "v0", "v1"]],
    ]


@pytest.mark.parametrize(
    "q",
    [
        "How many parcels were packed by more distinct depots than they were inspected by? "
        "Count each depot once per stage for that parcel, using zero if no depot performed the stage.",
        "How many parcels had more depots log Packed than Inspected? Count empty groups as zero.",
        "How many parcels had more depots with Packed than with Inspected? "
        "Count each depot once per stage even if it appears on both sides.",
        "How many parcels had more depots perform packed visits than perform inspected visits? "
        "Count each depot once per stage per parcel and use zero for a stage with no visits.",
        "How many parcels had packing at more different depots than they had inspections at? "
        "Use each parcel's entire history and count a depot in both tallies if it recorded both stages.",
        "How many parcels were packed at more depots than they were inspected at? "
        "Count a parcel that was never inspected as having zero inspecting depots.",
        "Count the parcels where the number of depots that ever logged Packed strictly exceeds "
        "the number that ever logged Inspected. For each parcel, count each depot once per stage, "
        "even if it appears in both groups. An empty group counts as zero.",
    ],
)
def test_independent_site_membership_and_missing_status(q):
    assert _plan(q) == {"result": ["distinct", "entity"], "steps": _counts("area")}


def test_scoped_entities_and_omitted_repeated_action():
    q = (
        "Looking across the full history of each East or West parcel, how many parcels had more "
        "distinct depots record a Packed visit than an Inspected one? Count each depot once per "
        "stage, even if it appears on both sides, and use zero for a stage with no matching depots."
    )
    scope = ["filter", ["or", ["eq", "region", ["zone", "East"]], ["eq", "region", ["zone", "West"]]]]
    assert _plan(q, RELATED) == {
        "grain": "detail",
        "result": ["distinct", "entity"],
        "steps": [scope, *_counts("area")],
    }


@pytest.mark.parametrize(
    "q",
    [
        "How many parcels had at least one Inspected visit and recorded Packed on more distinct days "
        "than they recorded Inspected? Count a day with both stages toward both day totals.",
        "Among parcels that recorded at least one inspection, how many had more different dates with "
        "packing than dates with inspections? Count a date with both stages toward both totals.",
        "For each parcel that reported an inspection at least once, compare the number of calendar days "
        "with Packed against the number with Inspected. Count each date once per stage, even when both "
        "occurred that day. Give me the number of parcels where the Packed total was higher.",
    ],
)
def test_presence_is_a_separate_event_count_and_never_a_row_filter(q):
    result = _plan(q)
    assert result is not None
    group, keep = result["steps"]
    assert group[:2] == ["group", ["entity"]]
    cols = list(group[2].values())
    assert len(cols) == 3 and keep[1][0] == "and"
    assert ["count_if", _state("I")] in cols
    names = {str(expr): name for name, expr in group[2].items()}
    assert ["gt", names[str(["count_if", _state("I")])], 0] in keep[1]
    left, right = [names[str(["distinct", ["if", _state(code), "day"]])] for code in ("P", "I")]
    assert ["gt", left, right] in keep[1]


@pytest.mark.parametrize(
    "q",
    [
        "How many parcels had more dates with Packed than with Inspected and had at least two inspections?",
        "How many parcels had at least two inspections and more dates with Packed than with Inspected?",
        "How many parcels had more dates with Packed than with Inspected? "
        "Include only parcels with at least two inspections.",
    ],
)
def test_population_guard_can_precede_or_follow_the_comparison(q):
    plan = _plan(q)
    assert plan is not None
    group, keep = plan["steps"]
    required = next(k for k, v in group[2].items() if v == ["count_if", _state("I")])
    assert ["ge", required, 2] in keep[1]


def test_both_statuses_mandatory_is_different_from_allowing_overlap():
    q = "How many parcels had more dates with Packed than with Inspected? Both stages must be present."
    plan = _plan(q)
    assert plan is not None
    group, keep = plan["steps"]
    assert keep[1][0] == "and" and len(keep[1]) == 4
    for status in ("I", "P"):
        required = next(k for k, v in group[2].items() if v == ["count_if", _state(status)])
        assert ["gt", required, 0] in keep[1]


def test_named_winner_and_rebound_status_values():
    q = (
        "For each parcel, compare the number of different depots that inspected it with the number of "
        "different depots that packed it, treating an absent stage as zero depots. "
        "Count each parcel once if the packing count is strictly higher."
    )
    renamed = EVENTS.model_copy(update={"states": (("Inspected", "A"), ("Packed", "B"))})
    assert _plan(q, renamed) == {"result": ["distinct", "entity"], "steps": _counts("area", "A", "B", "lt")}
    swapped = _plan(q.replace("higher", "lower"), renamed)
    assert swapped is not None and swapped["steps"] == _counts("area", "A", "B")


def test_count_events_and_compare_signed_totals_with_a_separate_limit():
    assert _plan("How many parcels had fewer packed visits than inspected visits?") == {
        "result": ["distinct", "entity"],
        "steps": _counts(None, op="lt"),
    }
    plan = _plan(
        "Count parcels that had a net fee on packed visits below -35 cents and more total fees "
        "on packed visits than on inspected visits."
    )
    assert plan is not None
    derive, group, keep = plan["steps"]
    assert list(derive[1].values()) == [["if", _state(code), "cents", 0] for code in ("P", "I")]
    assert list(group[2].values()) == [["sum", key] for key in derive[1]]
    lhs, rhs = group[2]
    assert keep == ["filter", ["and", ["lt", lhs, -35], ["gt", lhs, rhs]]]


@pytest.mark.parametrize(
    "bad",
    [
        "were packed on more depots than they were inspected on",
        "had more days with packed visits than inspected visits",
        "had more visits with Packed than depots with Inspected",
        "had more depots record Packed than dates with Inspected",
        "had no more depots with packing than with inspections",
        "did not have fewer dates with inspections than with packing",
        "had more depots with Packed than with Packed",
        "had more depots log Packed than log Inspected and Posted",
        "had more depots record a Packed visit than an Inspected 1",
        "had more depots record a Packed visit than an Inspected 1 and had one Posted visit",
        "had more dates with Packed than with Inspected? Use zero if no day performed the stage",
        "had a net fee below -35 boxes and more packed visits than inspected visits",
        "had more depots record Packed than record Inspected last month",
        "had more depots record Packed than record Inspected? Include ties",
        "had more depots record Packed than record Inspected? Count each day once per stage",
        "had more depots record Packed than record Inspected? Count each depot once per driver",
        "had more depots record Packed than record Inspected? Use zero for a stage with no dates",
        "had more depots with Packed than with Inspected? Use one if no depot performed the stage",
        "had more depots with Packed than with Inspected? Count each depot on only one side",
        "had more depots with Packed than with Inspected? Use zero if no driver performed the stage",
        "had more depots with Packed than with Inspected? Count a day with both stages toward both totals",
        "had more days with Packed than with Inspected? Count a day with both stages in both depot totals",
        "had more days with Packed than with Inspected? Count each day once per stage for each depot",
        "had more depots with Packed than with Inspected? "
        "Count a parcel that was never inspected as having zero packing depots",
        "had more days with Packed than with Inspected and had at least -1 inspections",
        "had more depots with Packed than with Inspected? Also return the parcel identifiers",
    ],
)
def test_mixed_axes_unassigned_modifiers_and_negation_refuse(bad):
    assert _plan(f"How many parcels {bad}?") is None


@pytest.mark.parametrize(
    "q",
    [
        "How many depots had more visits with Packed than with Inspected?",
        "For each parcel, compare dates with packing against dates with inspections. "
        "Count each parcel once if the Posted count is higher.",
        "How many East parcels had more depots with packing than with inspections in West?",
        "How many parcels that were packed had more inspections than posted visits?",
    ],
)
def test_do_not_turn_event_mentions_into_parent_or_site_attributes(q):
    assert _plan(q, RELATED) is None


@pytest.mark.parametrize(
    "q",
    [
        "How many work orders recorded Started operations on more days than they were completed?",
        "How many work orders recorded Started operations on more days than were completed?",
        "How many orders had more days with completed operations than with cancelled operations "
        "and with paused operations?",
        "How many orders had more days with completed operations than with cancelled operations "
        "and with no paused operations?",
    ],
)
def test_parent_state_or_parallel_operand_cannot_be_an_event_guard(q):
    assert _plan(q, binding(52)) is None


@pytest.mark.parametrize(
    ("q", "axis"),
    [
        ("How many parcels recorded Packed visits on more days than they recorded Inspected?", "day"),
        (
            "How many parcels recorded Packed visits at more distinct depots than they had inspections at?",
            "area",
        ),
        ("How many parcels had more distinct depots log Packed than log Inspected?", "area"),
    ],
)
def test_explicit_activity_on_both_sides_is_bound_to_events(q, axis):
    assert _plan(q, RELATED) == {"grain": "detail", "result": ["distinct", "entity"], "steps": _counts(axis)}
