"""Calendar constraints compose independently of release vocabulary and requested measure."""

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.coverage import missing_dependency
from ontaix_engine.analytics.event_program import compile_program
from ontaix_engine.analytics.scoped_draft import Release
from trial.related_data import bind
from trial.relation_time import build
from trial.semantic_terms import terms

EVENTS = EventRelease(
    table="memory.ops.scans",
    revision="r1",
    scope="local",
    item="scan",
    entity="parcel",
    fields=("scan_id", "parcel_id", "scan_day", "state", "grams", "fee_cents", "memo", "hub", "tagged"),
    states=(("Received", "R"), ("Sorted", "S"), ("Loaded", "L")),
    areas=("Aster", "Briar", "Clover"),
    permitted_areas=("Briar", "Aster"),
    flag="tag",
    definition="marker",
)
PAIRED = bind(
    EVENTS,
    "parcels",
    ("parcel_id", "booking_day", "value_cents", "zone"),
    ("Sun", "Moon"),
    "r2",
)


def _plan(question, report, release: Release = EVENTS):
    text = terms(question, release).replace("booking day", "@opened")
    plan = build(text, release, report)
    assert plan is not None, text
    compile_program(plan, release)
    assert missing_dependency(question, plan, release) is None
    return plan


def _status(code):
    return ["eq", "status", ["state", code]]


def test_fully_scoped_milestones_are_evaluated_before_filtering_the_counted_rows():
    plan = _plan(
        "How many different parcels in Moon had at least two Sorted scans at Briar on dates "
        "before their latest Loaded scan without a tag and after their first Received scan at Aster? "
        "Require both milestones and count each parcel only once. Return zero if none qualify.",
        "entities",
        PAIRED,
    )
    finish = ["and", _status("L"), ["eq", "flag", False]]
    start = ["and", _status("R"), ["eq", "area", ["place", "Aster"]]]
    target = ["and", _status("S"), ["eq", "area", ["place", "Briar"]]]
    assert plan == {
        "grain": "detail",
        "steps": [
            ["filter", ["eq", "region", ["zone", "Moon"]]],
            [
                "window",
                ["entity"],
                {"v0": ["max", ["if", finish, "day"]], "v1": ["min", ["if", start, "day"]]},
            ],
            ["filter", ["and", target, ["lt", "day", "v0"], ["gt", "day", "v1"]]],
            ["group", ["entity"], {"v2": ["count"]}],
            ["filter", ["ge", "v2", 2]],
        ],
        "result": ["distinct", "entity"],
    }


@pytest.mark.parametrize(
    ("relation", "start", "end"),
    [
        ("at most 4 calendar days after", -4, -1),
        ("fewer than 4 days before", 1, 3),
        ("between 3 and 6 days after", -6, -3),
        ("2 through 5 days inclusive before", 2, 5),
        ("exactly 1 day before", 1, 1),
        ("on the same calendar date as", 0, 0),
    ],
)
def test_any_witness_within_range_preserves_each_target_row_once(relation, start, end):
    plan = _plan(
        f"Sum the signed fees for Sorted scans {relation} a Received scan for the same parcel.", "cents"
    )
    assert plan["steps"] == [
        ["window", ["entity"], {"v0": ["range", start, end, ["count_if", _status("R")]]}],
        ["filter", ["and", _status("S"), ["gt", "v0", 0]]],
    ]
    assert plan["result"] == ["sum", "cents"]


@pytest.mark.parametrize(
    ("phrase", "condition"),
    [
        ("on or after", ["ge", "day", "opened"]),
        ("strictly before", ["lt", "day", "opened"]),
        ("on", ["eq", ["days", "opened", "day"], 0]),
    ],
)
def test_parent_date_never_uses_an_observed_detail_in_its_place(phrase, condition):
    plan = _plan(
        f"For Sun parcels, how many grams in total from Loaded scans {phrase} each parcel’s booking day?",
        "units",
        PAIRED,
    )
    assert plan["steps"] == [
        ["filter", ["eq", "region", ["zone", "Sun"]]],
        ["filter", ["and", _status("L"), condition]],
    ]
    assert plan["result"] == ["sum", "units"]


def test_two_independent_ranges_can_mix_parent_and_filtered_event_anchors():
    plan = _plan(
        "Count the Sorted scans within 7 days after each parcel's booking day but at least "
        "3 calendar days before its last tagged Loaded scan. Count each scan only once.",
        "rows",
        PAIRED,
    )
    end = ["and", ["eq", "flag", True], _status("L")]
    assert plan["steps"] == [
        ["window", ["entity"], {"v0": ["max", ["if", end, "day"]]}],
        [
            "filter",
            [
                "and",
                _status("S"),
                ["ge", ["days", "opened", "day"], 1],
                ["le", ["days", "opened", "day"], 7],
                ["ge", ["days", "day", "v0"], 3],
            ],
        ],
    ]
    assert plan["result"] == ["count"]


def test_exclusion_uses_the_entire_entity_history():
    plan = _plan(
        "How many distinct hubs saw Sorted scans on a later day than each parcel's first Received scan? "
        "Exclude parcels with any Loaded scan at Briar.",
        "areas",
    )
    reject = ["and", _status("L"), ["eq", "area", ["place", "Briar"]]]
    assert plan["steps"][0][2]["v1"] == ["count_if", reject]
    assert plan["steps"][-1][1] == ["and", _status("S"), ["gt", "day", "v0"], ["eq", "v1", 0]]
    assert plan["result"] == ["distinct", "area"]


def test_fronted_bound_and_subsequent_date_have_the_same_scope():
    a = _plan(
        "After the day of each parcel's first Received scan, on how many different calendar "
        "dates did Sorted scans occur?",
        "days",
    )
    b = _plan(
        "How many distinct days had Sorted scans after each parcel's earliest Received scan day?", "days"
    )
    assert a == b
    assert a["result"] == ["distinct", "day"]
    assert a["steps"][-1][1][-1] == ["gt", "day", "v0"]


def test_parent_totals_qualify_by_count_of_details_before_parent_filter():
    plan = _plan(
        "What is the total value in cents for Sun parcels with exactly 2 Loaded scans on "
        "or after the date of their first Sorted scan? Count each parcel once.",
        "parent",
        PAIRED,
    )
    assert plan == {
        "grain": "parent",
        "before": [
            ["window", ["entity"], {"v0": ["min", ["if", _status("S"), "day"]]}],
            ["filter", ["and", _status("L"), ["ge", "day", "v0"]]],
        ],
        "rollup": {"v1": ["count"]},
        "steps": [
            ["filter", ["eq", "region", ["zone", "Sun"]]],
            ["filter", ["eq", "v1", 2]],
        ],
        "result": ["sum", "budget"],
    }


def test_no_events_after_a_milestone_requires_that_milestone_to_exist():
    plan = _plan(
        "How many parcels had no Loaded scan on a date later than their first Sorted scan? "
        "Exclude parcels without a Sorted scan.",
        "entities",
    )
    assert plan["steps"] == [
        ["window", ["entity"], {"v0": ["min", ["if", _status("S"), "day"]]}],
        ["filter", ["not", ["null", "v0"]]],
        ["group", ["entity"], {"v1": ["count_if", ["and", _status("L"), ["gt", "day", "v0"]]]}],
        ["filter", ["eq", "v1", 0]],
    ]


@pytest.mark.parametrize(
    ("phrase", "low", "high"),
    [
        ("the day after", 1, 1),
        ("on the next calendar day after", 1, 1),
        ("in the 5 calendar days immediately following", 1, 5),
        ("within the first 5 days after", 1, 5),
        ("from 2 to 4 days after", 2, 4),
        ("at least 2 but no more than 4 days after", 2, 4),
        ("at least 2 days but no more than 4 days after", 2, 4),
        ("3 or more days after", 3, None),
    ],
)
def test_durations_keep_named_lower_and_upper_endpoints(phrase, low, high):
    plan = _plan(
        f"How many parcels had a Loaded scan {phrase} their earliest Received scan?",
        "entities",
    )
    gap = ["days", "v0", "day"]
    expected = [["eq", gap, low]] if low == high else [["ge", gap, low]]
    if high is not None and low != high:
        expected.append(["le", gap, high])
    assert plan["steps"][-1][1][2:] == expected


def test_first_target_is_selected_independently_of_the_calendar_test():
    plan = _plan(
        "Count parcels whose earliest Loaded scan at Briar occurred more than 2 days after "
        "their last Sorted scan.",
        "entities",
    )
    target = ["and", _status("L"), ["eq", "area", ["place", "Briar"]]]
    assert plan["steps"] == [
        [
            "window",
            ["entity"],
            {"v0": ["max", ["if", _status("S"), "day"]], "v1": ["min", ["if", target, "day"]]},
        ],
        [
            "filter",
            ["and", target, ["ge", ["days", "v0", "day"], 3], ["eq", ["days", "v1", "day"], 0]],
        ],
    ]


def test_opening_relative_parent_sum_tests_one_independently_selected_date():
    plan = _plan(
        "Sum values for parcels whose first Sorted scan fell within 4 days before their booking day.",
        "parent",
        PAIRED,
    )
    gap = ["days", "v0", "opened"]
    assert plan == {
        "grain": "parent",
        "rollup": {"v0": ["min", ["if", _status("S"), "day"]]},
        "steps": [["filter", ["and", ["ge", gap, 1], ["le", gap, 4]]]],
        "result": ["sum", "budget"],
    }


def test_followup_can_resolve_calendar_axis_without_relaxing_the_tail():
    plan = _plan(
        "How many parcels had a Sorted scan after their last Received scan? Compare calendar dates only. "
        "Exclude same day scans and count each parcel once, even if several scans qualify.",
        "entities",
    )
    assert plan["steps"][-1][1] == ["and", _status("S"), ["gt", "day", "v0"]]


def test_parent_without_earlier_match_includes_missing_detail():
    plan = _plan("How many parcels had no Sorted scans before their booking day?", "entities", PAIRED)
    assert plan == {
        "grain": "parent",
        "rollup": {"v0": ["min", ["if", _status("S"), "day"]]},
        "steps": [["filter", ["or", ["null", "v0"], ["not", ["lt", "v0", "opened"]]]]],
        "result": ["distinct", "entity"],
    }


def test_parent_total_existence_after_opening_requires_at_least_one_late_match():
    plan = _plan(
        "What was the total value for parcels with a Sorted scan more than 3 days after their booking day?",
        "parent",
        PAIRED,
    )
    assert plan["rollup"] == {"v0": ["max", ["if", _status("S"), "day"]]}
    assert plan["steps"] == [["filter", ["ge", ["days", "opened", "v0"], 4]]]


def test_parent_scope_and_date_can_be_written_without_possessives():
    plan = _plan(
        "Among parcels in Sun, how many distinct hubs had at least one Received scan on the booking day? "
        "If none qualify, return zero.",
        "areas",
        PAIRED,
    )
    assert plan["steps"] == [
        ["filter", ["eq", "region", ["zone", "Sun"]]],
        ["filter", ["and", _status("R"), ["eq", ["days", "opened", "day"], 0]]],
    ]


def test_qualified_per_entity_antecedent_on_the_right_of_a_milestone():
    plan = _plan(
        "How many Loaded scans occurred the calendar day immediately before the most recent "
        "Sorted scan for each parcel? Count each qualifying scan at most once.",
        "rows",
    )
    assert plan["steps"] == [
        ["window", ["entity"], {"v0": ["max", ["if", _status("S"), "day"]]}],
        ["filter", ["and", _status("L"), ["eq", ["days", "day", "v0"], 1]]],
    ]


@pytest.mark.parametrize(
    "text",
    [
        "after their first @s1 @event",
        "after their first @s1 @event and before their last @s2 @event day",
        "on a day before any @s1 @event",
        "on or after their first @s1 @event day except sundays",
        "on a day after their first @s1 @event at @a0 or @a1",
        "on a day after their first @s1 @event ? exclude @entity with no @s2 @event",
        "on a day after their first @s1 @event ? count each @entity twice",
        "on a day after their first @s1 @event ? return 1 if none qualify",
        "on or after their first @s1 @event day ? exclude same day @event",
        "on the same day as a @s0 @event",
        "on the same day as an @event",
        "on a day after their first @s1 @event and",
        "on a day after their first @s1 @event ? compare dates only if @flag",
        "on a day after their 2nd @s1 @event",
        "on a day after their first @s99 @event",
        "on a day after their first @s1 @event in @a07",
        "on a day after their first @s1 @event with @flag without @flag",
        "on a day after their first @s1 @event and after their last @s2 @event",
        "on a day after their first @s1 @event or before their last @s2 @event",
        "between 7 and 2 days before their first @s1 @event",
        "0 days after their first @s1 @event",
        "at least 3661 days after their first @s1 @event",
        "more than 2 business days after their first @s1 @event",
        "within 2 days of their first @s1 @event",
        "on or after their @opened",
    ],
)
def test_uncertain_axis_unsupported_scope_and_unconsumed_modifiers_decline(text):
    assert build("how many @entity had a @s0 @event " + text, EVENTS, "entities") is None


def test_unqualified_row_milestone_cannot_assume_a_global_or_local_scope():
    assert build("count @event on a day after the first @s1 @event", EVENTS, "rows") is None
    assert build("sum @budget for @entity with @event 1 day after @opened", PAIRED, "parent") is None


@pytest.mark.parametrize(
    "text",
    [
        "how many @entity had no @s0 @event after their first @s1 @event day",
        "how many @entity had no @s0 @event after their @opened and before their last @s1 @event day",
        "how many @entity had no @s0 @event within 5 days after their @opened",
        "how many @entity had no @s0 @event before their @opened ? exclude @entity with a @s2 @event",
        "how many @entity had exactly 2 @s0 @event after their @opened ? count each @event once",
        "how many @entity had an @event before their @opened ? count each @entity once , then by @area",
    ],
)
def test_no_implicit_empty_history_or_missing_qualifier(text):
    assert build(text, PAIRED, "entities") is None


@pytest.mark.parametrize(
    "constraint",
    [
        "with no Sorted scan on any day strictly between that earliest Received date and the "
        "qualifying Loaded date",
        "without a Sorted scan on an intervening day",
        "with no Sorted scan strictly between those dates",
    ],
)
def test_intervening_event_on_either_endpoint_is_allowed(constraint):
    plan = _plan(
        "How many parcels were Loaded at least once from two to nine days after their first "
        f"Received scan day, {constraint}? Consider scans across all hubs and count each parcel once.",
        "entities",
    )
    obstruction = ["and", _status("S"), ["gt", "day", "v0"]]
    gap = ["days", "v0", "day"]
    assert plan["steps"] == [
        ["window", ["entity"], {"v0": ["min", ["if", _status("R"), "day"]]}],
        ["window", ["entity"], {"v1": ["min", ["if", obstruction, "day"]]}],
        [
            "filter",
            [
                "and",
                _status("L"),
                ["ge", gap, 2],
                ["le", gap, 9],
                ["or", ["null", "v1"], ["le", "day", "v1"]],
            ],
        ],
    ]


def test_mirrored_exclusion_looks_back_from_the_late_anchor():
    plan = _plan(
        "How many Received scans occurred within eight days before each parcel's last Loaded scan, "
        "with no Sorted scan at Aster on any intervening day?",
        "rows",
    )
    block = ["and", _status("S"), ["eq", "area", ["place", "Aster"]]]
    earlier = ["and", block, ["lt", "day", "v0"]]
    assert plan["steps"][1][2]["v1"] == ["max", ["if", earlier, "day"]]
    assert plan["steps"][-1][1][-1] == ["or", ["null", "v1"], ["ge", "day", "v1"]]


@pytest.mark.parametrize(
    "restriction",
    [
        "Ignore all activity before the booking day when identifying that earliest Loaded scan",
        "Exclude scans before the booking day when finding the first Loaded date",
        "Use only scans on or after the booking day to determine the first Loaded scan",
    ],
)
def test_opening_cutoff_scopes_the_milestone_only_when_requested(restriction):
    ask = (
        "How many parcels had at least one Sorted or Received scan on or after the booking day "
        "but strictly before the date of their first Loaded scan?"
    )
    ordinary = _plan(ask, "entities", PAIRED)
    constrained = _plan(ask + f" {restriction}, and count each qualifying parcel once.", "entities", PAIRED)
    assert ordinary["steps"][0] == ["window", ["entity"], {"v0": ["min", ["if", _status("L"), "day"]]}]
    assert constrained["steps"][0] == ["filter", ["ge", "day", "opened"]]
    assert constrained["steps"][1] == ordinary["steps"][0]
    assert constrained["steps"][-1][1] == [
        "and",
        ["or", _status("S"), _status("R")],
        ["lt", "day", "v0"],
    ]


def test_cutoff_scoped_to_milestone_does_not_remove_earlier_targets():
    plan = _plan(
        "How many Received scans fell before the date of each parcel's last Loaded scan? "
        "When determining that last Loaded scan, consider only scans on or after the booking day.",
        "rows",
        PAIRED,
    )
    anchor = ["and", _status("L"), ["ge", "day", "opened"]]
    assert plan["steps"] == [
        ["window", ["entity"], {"v0": ["max", ["if", anchor, "day"]]}],
        ["filter", ["and", _status("R"), ["lt", "day", "v0"]]],
    ]


def test_every_event_on_next_observed_date_preserves_original_multiplicity():
    plan = _plan(
        "For how many Received scans did the parcel's next day of scans fall within the following "
        "four calendar days, with every scan at that parcel on that next day marked Sorted? "
        "Count each original Received scan separately and exclude any with no later scan at the parcel.",
        "rows",
    )
    assert plan["steps"] == [
        [
            "group",
            ["entity", "day"],
            {"v0": ["count_if", _status("R")], "v1": ["count_if", ["not", _status("S")]]},
        ],
        ["window", ["entity"], {"v2": ["lead", "day", 1], "v3": ["lead", "v1", 1]}],
        ["filter", ["and", ["le", ["days", "day", "v2"], 4], ["eq", "v3", 0]]],
    ]
    assert plan["result"] == ["sum", "v0"]


def test_previous_active_day_and_existential_qualification_reverse_the_distance():
    plan = _plan(
        "How many Loaded scans had the same parcel's previous active date within 6 days, "
        "with at least one scan on that date marked Received?",
        "rows",
    )
    assert plan["steps"][0][2]["v1"] == ["count_if", _status("R")]
    assert plan["steps"][1][2]["v2"] == ["lag", "day", 1]
    assert plan["steps"][-1][1] == ["and", ["le", ["days", "v2", "day"], 6], ["gt", "v3", 0]]


def test_next_active_date_with_opening_delay_and_no_matching_status():
    plan = _plan(
        "How many Sorted scans had the same parcel's next observed day between 2 and 5 days later, "
        "with no Loaded scan on that date?",
        "rows",
    )
    gap = ["days", "day", "v2"]
    assert plan["steps"][0][2]["v1"] == ["count_if", _status("L")]
    assert plan["steps"][-1][1] == ["and", ["ge", gap, 2], ["le", gap, 5], ["eq", "v3", 0]]


@pytest.mark.parametrize(
    ("text", "report"),
    [
        (
            "how many @entity were @s1 3 days after their first @s0 , with no @s2 between those days",
            "entities",
        ),
        (
            "how many @entity were @s1 3 days after their first @s0 , with no @s2 strictly between "
            "that last @s0 day and the qualifying @s1 day",
            "entities",
        ),
        (
            "how many @entity were @s1 3 days after their first @s0 , with no @s2 strictly between "
            "that first @s0 day and the qualifying @s2 day",
            "entities",
        ),
        (
            "how many @entity had @s1 or @s2 @event on or after the @opened and before their first @s0 day "
            "? ignore all activity before the @opened when identifying that first @s1",
            "entities",
        ),
        (
            "how many @entity had @s1 @event on or after the @opened and before their first @s0 day "
            "? ignore all activity on or before the @opened when identifying that first @s0",
            "entities",
        ),
        (
            "count @s1 @event had the @entity next active date within 8 days , with all @event marked @s0",
            "rows",
        ),
        (
            "count @s1 @event had the @entity next active date within the previous 8 days , "
            "with every @event on that day marked @s0",
            "rows",
        ),
        (
            "count @s1 @event had the @entity next active date within 8 days , "
            "with every @event on that day marked @s0 ? count each original @s2 @event separately",
            "rows",
        ),
    ],
)
def test_cross_references_and_day_order_must_agree(text, report):
    assert build(text, PAIRED, report) is None
