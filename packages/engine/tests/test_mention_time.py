"""Check scoped calendar proposals against released names, roles and boundaries."""

import pytest

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.mention_time import propose
from trial.related_data import bind
from trial.relation_path import _consistent
from trial.relation_terms import link
from trial.role_binding import validate_filters
from trial.role_path import _normalized

EVENTS = EventRelease(
    table="memory.ops.scans",
    revision="r1",
    scope="local",
    item="scan",
    entity="parcel",
    fields=("scan_id", "parcel_id", "scan_day", "state", "grams", "fee_cents", "memo", "hub", "tagged"),
    states=(("Received", "Z"), ("Sorted", "Y"), ("Loaded", "X"), ("Returned", "W")),
    areas=("Aster", "Briar", "Clover"),
    permitted_areas=("Briar", "Aster"),
    flag="tag",
    definition="marker",
)
PAIRED = bind(EVENTS, "parcels", ("parcel_id", "booking_day", "value_cents", "zone"), ("Sun", "Moon"), "r2")


def _propose(q: str, r: Release = EVENTS) -> dict | None:
    q = _normalized(q)
    return propose(q, link(q, r), r)


def _plan(q: str, r: Release = EVENTS) -> dict:
    plan = _propose(q, r)
    assert plan is not None
    validate_filters(plan, r)
    assert _consistent(_normalized(q), plan, r)
    return plan


def _status(code: str) -> list:
    return ["eq", "status", ["state", code]]


FORWARD = (
    "Looking across all hubs, count distinct parcels with at least one Loaded scan "
    "2 to 9 calendar days after the parcel's first-ever Sorted day and no Returned scan "
    "on any date strictly between those two days. Any qualifying load is enough to count the parcel."
)


def test_scoped_mentions_keep_target_anchor_and_interruption_distinct():
    plan = _plan(FORWARD)
    gap = ["days", "v0", "day"]
    obstruction = ["and", _status("W"), ["gt", "day", "v0"]]
    assert plan["result"] == ["distinct", "entity"]
    assert plan["steps"] == [
        ["window", ["entity"], {"v0": ["min", ["if", _status("Y"), "day"]]}],
        ["window", ["entity"], {"v1": ["min", ["if", obstruction, "day"]]}],
        [
            "filter",
            [
                "and",
                _status("X"),
                ["ge", gap, 2],
                ["le", gap, 9],
                ["or", ["null", "v1"], ["le", "day", "v1"]],
            ],
        ],
    ]


@pytest.mark.parametrize(
    ("distance", "expected"),
    [
        ("strictly between 2 and 8 days before", [("ge", -7), ("le", -3)]),
        ("within 5 days after", [("ge", 1), ("le", 5)]),
        ("on or before", [("le", 0)]),
        ("more than 4 days before", [("le", -5)]),
        ("on the same calendar date as", [("eq", 0)]),
        ("at least 3 days after", [("ge", 3)]),
    ],
)
def test_signed_offsets_follow_side_and_extreme(distance, expected):
    plan = _plan(f"How many parcels were Sorted at least once {distance} their latest Received day?")
    first, last = plan["steps"]
    assert first[2]["v0"] == ["max", ["if", _status("Z"), "day"]]
    assert last[1][1] == _status("Y")
    assert last[1][2:] == [[op, ["days", "v0", "day"], n] for op, n in expected]


def test_antecedent_reverse_range_and_intervening_day_keep_endpoint_ties():
    q = (
        "Find each parcel's last Returned date. Count the parcel once if it was "
        "Sorted on any of the previous six days and there was no Loaded scan on the dates "
        "strictly between that last return and the qualifying sort. A load on either endpoint is allowed."
    )
    plan = _plan(q)
    _, obstruction, last = plan["steps"]
    assert obstruction[2]["v1"] == ["max", ["if", ["and", _status("X"), ["lt", "day", "v0"]], "day"]]
    assert last[1][-1] == ["or", ["null", "v1"], ["ge", "day", "v1"]]
    assert _propose(q.replace("last return", "first return")) is None
    assert _propose(q.replace("A load", "A return")) is None


BEFORE = (
    "How many distinct Moon parcels had a Received or Sorted scan on or after the booking day "
    "but strictly before the first day a Loaded scan was logged on or after that booking day? "
    "Ignore activity before the booking day and exclude parcels with no qualifying load."
)


def test_shared_cutoff_precedes_anchor_selection_and_preserves_region():
    plan = _plan(BEFORE, PAIRED)
    assert plan["grain"] == "detail"
    scope, anchor, test = plan["steps"]
    assert scope == ["filter", ["and", ["eq", "region", ["zone", "Moon"]], ["ge", "day", "opened"]]]
    assert anchor[2]["v0"] == ["min", ["if", _status("X"), "day"]]
    assert test[1][1] == ["or", _status("Z"), _status("Y")]
    assert test[1][2] == ["le", ["days", "v0", "day"], -1]
    assert _propose(BEFORE.replace("qualifying load", "qualifying sort"), PAIRED) is None
    assert _propose(BEFORE.replace("before the booking", "after the booking"), PAIRED) is None


@pytest.mark.parametrize("role", ["shared", "target", "anchor"])
def test_cutoff_cannot_migrate_between_uses(role):
    target = " on or after its booking day but" if role != "anchor" else ""
    anchor = " on or after its booking day" if role != "target" else ""
    q = f"How many parcels had a Sorted scan{target} before their earliest Loaded scan{anchor}?"
    plan = _plan(q, PAIRED)
    *scope, window, test = plan["steps"]
    cutoff = ["ge", "day", "opened"]
    assert scope == ([["filter", cutoff]] if role == "shared" else [])
    assert window[2]["v0"][1][1] == (["and", _status("X"), cutoff] if role == "anchor" else _status("X"))
    assert test[1][1] == (["and", _status("Y"), cutoff] if role == "target" else _status("Y"))


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("Loaded scan", "Loaded scan at Briar"),
        ("first-ever", "global first"),
        ("after", "before or after"),
        ("2 to 9", "9 to 2"),
        ("2 to 9", "not 2 to 9"),
        ("strictly between", "on or between"),
        ("at least one", "exactly one"),
        ("Any qualifying load", "Any qualifying sort"),
        ("no Returned", "a Returned"),
        ("no Returned", "no approved Returned"),
        ("distinct parcels", "distinct hubs"),
        ("distinct parcels", "distinct parcels per hub"),
        ("to count the parcel.", "to count the parcel. Return the fees too."),
    ],
)
def test_conflicting_or_unaccounted_mentions_decline(old, new):
    assert _propose(FORWARD.replace(old, new)) is None


NEXT = (
    "Count the individual Received scans for which the parcel's next day of scans "
    "was 2 to 8 calendar days later, inclusive, and every scan for that parcel on that next day "
    "was Loaded. Count multiple Received scans on the same day separately and leave out Received scans "
    "with no later scan for that parcel."
)


def test_active_day_order_precedes_peer_test_and_retains_source_multiplicity():
    plan = _plan(NEXT)
    assert plan["result"] == ["sum", "v0"]
    daily, window, test = plan["steps"]
    assert daily == [
        "group",
        ["entity", "day"],
        {"v0": ["count_if", _status("Z")], "v1": ["count_if", ["not", _status("X")]]},
    ]
    assert window == ["window", ["entity"], {"v2": ["lead", "day", 1], "v3": ["lead", "v1", 1]}]
    assert test[1][1:] == [
        ["ge", ["days", "day", "v2"], 2],
        ["le", ["days", "day", "v2"], 8],
        ["eq", "v3", 0],
    ]


def test_reverse_active_calendar_with_existential_peer():
    q = (
        "For how many Sorted scans did the same parcel's previous active date "
        "fall within the preceding five days, with some Loaded scan on that previous date?"
    )
    plan = _plan(q)
    assert plan["steps"][0][2]["v1"] == ["count_if", _status("X")]
    assert plan["steps"][1][2]["v2"] == ["lag", "day", 1]
    assert plan["steps"][2][1] == ["and", ["le", ["days", "v2", "day"], 5], ["gt", "v3", 0]]


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("the parcel's", "any parcel's"),
        ("next day of scans", "next day of Loaded scans"),
        ("later,", "earlier,"),
        ("that next day", "that previous day"),
        ("every scan", "not every scan"),
        ("2 to 8", "at most 2 to 8"),
        ("multiple Received", "multiple Loaded"),
        ("no later", "no earlier"),
        ("separately", "only once"),
        ("Loaded.", "Loaded at Aster."),
    ],
)
def test_ambiguous_adjacency_or_conflicting_multiplicity_declines(old, new):
    assert _propose(NEXT.replace(old, new)) is None


def test_next_active_date_is_not_rewritten_as_one_calendar_day_later():
    q = (
        "Find the next date after each Returned scan when that parcel had any scans. "
        "Count the Returned scan if that date was 3 to 5 calendar days later, including both endpoints, "
        "and all scans for that parcel that day were Sorted. Skip any with no subsequent scan date."
    )
    plan = _plan(q)
    assert plan["steps"][0][2]["v0"] == ["count_if", _status("W")]
    assert plan["steps"][2][1][1:3] == [
        ["ge", ["days", "day", "v2"], 3],
        ["le", ["days", "day", "v2"], 5],
    ]
    assert _propose(q.replace("any scans", "any Sorted scans")) is None
    assert _propose(q.replace("Count the Returned", "Count the Received")) is None
    assert _propose(q.replace("no subsequent scan", "no subsequent inspection")) is None


def test_separate_cutoff_or_witness_can_stand_alone():
    q = "How many parcels had a Loaded scan 2 days before their last Sorted day?"
    cutoff = _plan(q + " Ignore scans before the booking day.", PAIRED)
    assert cutoff["steps"][0] == ["filter", ["ge", "day", "opened"]]
    witness = _plan(q + " Any qualifying load suffices to count the parcel.")
    assert witness == _plan(q)
    assert _propose(q + " Any qualifying sort suffices to count the parcel.") is None


def test_cutoff_limited_to_anchor_rechecks_extreme_and_status():
    q = (
        "How many parcels had a Sorted scan on or after the booking day but before their first Loaded day? "
        "Ignore all activity before the booking day when finding that earliest Loaded scan."
    )
    plan = _plan(q, PAIRED)
    assert plan["steps"][0] == ["filter", ["ge", "day", "opened"]]
    assert _propose(q.replace("earliest", "latest"), PAIRED) is None
    assert _propose(q.replace("earliest Loaded", "earliest Received"), PAIRED) is None
    assert _propose(q.replace("before the booking", "on or before the booking"), PAIRED) is None


def test_bare_event_order_is_not_a_calendar_comparison():
    assert _propose("How many parcels had a Sorted scan after their first Received scan?") is None


@pytest.mark.parametrize(
    ("prefix", "suffix"),
    [
        ("Ignore scans before the booking day. ", ""),
        ("", " Ignore scans before the booking day."),
        ("", " Ignore scans before the booking day when finding that first Received scan."),
    ],
)
def test_detached_cutoff_does_not_turn_sequence_order_into_calendar_order(prefix, suffix):
    q = prefix + "How many parcels had a Sorted scan after their first Received scan?" + suffix
    assert _propose(q, PAIRED) is None
    explicit = _plan(q.replace("after their", "2 days after their"), PAIRED)
    assert explicit["steps"][-1][1][-1] == ["eq", ["days", "v0", "day"], 2]
