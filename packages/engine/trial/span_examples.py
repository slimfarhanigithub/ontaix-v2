"""Independent development examples for the span path. No model, database or holdout text.

Every question is invented for QA over the synthetic fixture bindings of
trial.portable_fixtures (51 textile treatments, 52 maintenance operations with
work order parents, 53 instrument checks). Each family is one calculation in
several wordings; its typed plan is written from the wording and the lowering
rules of synth_lower, never captured from a run. Each family's program is
given per wording because value numbers follow reading order.
"""

from __future__ import annotations

from trial.synth_examples import (
    AMBER,
    BASIN,
    CANCELLED,
    COMPLETED,
    FIXED,
    RINSED,
    TINTED,
    WRITTEN,
)

PAUSED = ["eq", "status", ["state", "P"]]
PULLEY = ["eq", "area", ["place", "Pulley"]]

# A peak over entities qualified by several clauses (more than the builder may place).
PEAK_PLAN = WRITTEN[3]
PEAK = (
    (53, WRITTEN[1], WRITTEN[2]),
    (
        53,
        "Among weather stations that recorded at least 2 Drift checks, a Leak check at Ridge "
        "and a Passed check at Marsh, what is the largest total adjustment?",
        WRITTEN[2],
    ),
    (
        53,
        "What is the highest total adjustment among weather stations with at least 2 Drift checks, "
        "a Leak check at Ridge and a Passed check at Marsh?",
        WRITTEN[2],
    ),
)

# A difference of two scoped totals over entities qualified by a count.
SCOPED_PLAN = dict(
    steps=[
        [
            "group",
            ["entity"],
            {
                "v0": ["count_if", TINTED],
                "v1": ["sum", ["if", RINSED, "cents", 0]],
                "v2": ["sum", ["if", FIXED, "cents", 0]],
            },
        ],
        ["filter", ["ge", "v0", 2]],
        ["derive", {"v3": ["sub", "v1", "v2"]}],
    ],
    result=["sum", "v3"],
)
SCOPED = (
    (
        51,
        "For fabric batches with at least 2 Tinted treatments, "
        "what is the total dye cost of Rinsed treatments minus Fixed treatments?",
        "group entity; qualify n1(rows(p1)); report sum(cents,p2)-sum(cents,p3)",
    ),
    (
        51,
        "What is the total dye cost of Rinsed treatments minus Fixed treatments "
        "for fabric batches with at least 2 Tinted treatments?",
        "group entity; qualify n1(rows(p3)); report sum(cents,p1)-sum(cents,p2)",
    ),
    (
        51,
        "How much more dye cost did Rinsed treatments have than Fixed treatments "
        "in fabric batches with at least 2 Tinted treatments?",
        "group entity; qualify n1(rows(p3)); report sum(cents,p1)-sum(cents,p2)",
    ),
)

# A comparison of two differently qualified histories within entities that meet another count.
COMPARED_PLAN = dict(
    steps=[
        [
            "group",
            ["entity"],
            {"v0": ["count_if", FIXED], "v1": ["count_if", TINTED], "v2": ["count_if", RINSED]},
        ],
        ["filter", ["and", ["ge", "v0", 2], ["gt", "v1", "v2"]]],
    ],
    result=["distinct", "entity"],
)
COMPARED_TEXT = "group entity; qualify n1(rows(p1)) and rows(p2)>rows(p3); report groups"
COMPARED = (
    (
        51,
        "How many fabric batches with at least 2 Fixed treatments had more Tinted treatments "
        "than Rinsed treatments?",
        COMPARED_TEXT,
    ),
    (
        51,
        "Count fabric batches with at least 2 Fixed treatments and more Tinted treatments "
        "than Rinsed treatments.",
        COMPARED_TEXT,
    ),
    (
        51,
        "How many fabric batches that logged at least 2 Fixed treatments had more Tinted treatments "
        "than Rinsed treatments?",
        COMPARED_TEXT,
    ),
)

# Parents with zero qualifying rows, in a parent region, with two more conditions.
ABSENT_PLAN = dict(
    grain="parent",
    rollup={
        "v0": ["count_if", CANCELLED],
        "v1": ["count_if", COMPLETED],
        "v2": ["count_if", ["and", PAUSED, PULLEY]],
    },
    steps=[["filter", ["and", BASIN, ["eq", "v0", 0], ["ge", "v1", 2], ["ge", "v2", 1]]]],
    result=["count"],
)
ABSENT_TEXT = "group entity; qualify p1 and none(p2) and n1(rows(p3)) and any(p4 and p5); report groups"
ABSENT = (
    (
        52,
        "How many work orders in Basin had no Cancelled operation, at least 2 Completed operations "
        "and a Paused operation at Pulley?",
        ABSENT_TEXT,
    ),
    (
        52,
        "Count work orders in Basin with no Cancelled operation, at least 2 Completed operations "
        "and a Paused operation at Pulley.",
        ABSENT_TEXT,
    ),
    (
        52,
        "How many work orders in Basin never had a Cancelled operation but had at least 2 Completed "
        "operations and a Paused operation at Pulley?",
        ABSENT_TEXT,
    ),
)

# A difference of two row counts sharing a place written after a finite verb.
DIFFERENCE_PLAN = dict(
    steps=[
        [
            "group",
            [],
            {"v0": ["count_if", ["and", TINTED, AMBER]], "v1": ["count_if", ["and", RINSED, AMBER]]},
        ],
        ["derive", {"v2": ["sub", "v0", "v1"]}],
    ],
    result=["sum", "v2"],
)
DIFFERENCE = (
    (
        51,
        "How many more Tinted treatments than Rinsed treatments were recorded at Amber?",
        "report rows(p1 and p3)-rows(p2 and p3)",
    ),
    (
        51,
        "How many fewer Rinsed treatments than Tinted treatments were recorded at Amber?",
        "report rows(p2 and p3)-rows(p1 and p3)",
    ),
    (
        51,
        "How many fewer Rinsed treatments than Tinted treatments happened at Amber?",
        "report rows(p2 and p3)-rows(p1 and p3)",
    ),
)
# The same calculation in wording the bounded builder already reads.
DIFFERENCE_BUILT = "How many Tinted treatments minus Rinsed treatments were recorded at Amber?"
# Two readings of a modifier after a participle stay two options.
TWO_READINGS = (
    51,
    "How many more Tinted treatments than Rinsed treatments recorded at Amber were there?",
)

DRIFT = ["eq", "status", ["state", "D"]]
LEAK = ["eq", "status", ["state", "W"]]

# "the count of A exceeded the count of B" is the comparison "more A than B".
COUNTS_PLAN = dict(
    steps=[
        ["group", ["entity"], {"v0": ["count_if", DRIFT], "v1": ["count_if", LEAK]}],
        ["filter", ["gt", "v0", "v1"]],
    ],
    result=["distinct", "entity"],
)
COUNTS_TEXT = "group entity; qualify rows(p1)>rows(p2); report groups"
COUNTS = (
    (53, "How many weather stations had more Drift checks than Leak checks?", COUNTS_TEXT),
    (
        53,
        "How many weather stations had a count of Drift checks that exceeded the count of Leak checks?",
        COUNTS_TEXT,
    ),
    (
        53,
        "How many weather stations had a number of Drift checks greater than the number of Leak checks?",
        COUNTS_TEXT,
    ),
)
# Wrong plans for COUNTS: co-occurrence, and one row equal to both states (no row can match).
COOCCURRENCE = dict(
    steps=[
        ["group", ["entity"], {"v0": ["count_if", DRIFT], "v1": ["count_if", LEAK]}],
        ["filter", ["and", ["ge", "v0", 1], ["ge", "v1", 1]]],
    ],
    result=["distinct", "entity"],
)
CONTRADICTION = dict(steps=[["filter", ["and", DRIFT, LEAK]]], result=["distinct", "entity"])
CONTRADICTION_STEPS = dict(steps=[["filter", DRIFT], ["filter", LEAK]], result=["distinct", "entity"])
# The counterexample: co-occurrence is the right reading here, and the guard allows it.
BOTH = (53, "How many weather stations had a Drift check and a Leak check?")

# A threshold per entity per calendar day: grouped by both, distinct entities reported.
DAILY_PLAN = dict(
    steps=[["group", ["entity", "day"], {"v0": ["count_if", DRIFT]}], ["filter", ["ge", "v0", 2]]],
    result=["distinct", "entity"],
)
DAILY = (
    (53, "How many weather stations recorded at least 2 Drift checks on the same day?"),
    (53, "How many weather stations recorded at least 2 Drift checks on any one day?"),
)
# Wrong plans for DAILY: counted across all stations on a day, or across all days of a station.
ACROSS_STATIONS = dict(
    steps=[["window", ["day"], {"v0": ["count_if", DRIFT]}], ["filter", ["ge", "v0", 2]]],
    result=["distinct", "entity"],
)
ACROSS_DAYS = dict(
    steps=[["group", ["entity"], {"v0": ["count_if", DRIFT]}], ["filter", ["ge", "v0", 2]]],
    result=["distinct", "entity"],
)
# A day introduced by an article and qualified by its clause is the same daily threshold.
DAILY_ARTICLE = (
    53,
    "How many weather stations had a day with more than 2 Drift checks? Count each weather station once.",
)
DAILY_ARTICLE_PLAN = dict(
    steps=[["group", ["entity", "day"], {"v0": ["count_if", DRIFT]}], ["filter", ["gt", "v0", 2]]],
    result=["distinct", "entity"],
)
DAILY_ARTICLE_WRONG = dict(
    steps=[["group", ["entity"], {"v0": ["count_if", DRIFT]}], ["filter", ["gt", "v0", 2]]],
    result=["distinct", "entity"],
)
# Counterexample: a day after an anchor is a delay, not a group per day.
DELAY = (53, "How many weather stations had a Leak check a day after a Drift check?")
# A count comparison written downwards, and one beside another condition.
PASSED = ["eq", "status", ["state", "V"]]
COUNTS_LOWER = (
    53,
    "How many weather stations had a count of Leak checks that fell below the count of Drift checks?",
    "group entity; qualify rows(p1)<rows(p2); report groups",
)
COUNTS_LOWER_PLAN = dict(
    steps=[
        ["group", ["entity"], {"v0": ["count_if", LEAK], "v1": ["count_if", DRIFT]}],
        ["filter", ["lt", "v0", "v1"]],
    ],
    result=["distinct", "entity"],
)
COUNTS_FILTERED = (
    53,
    "How many weather stations with at least 2 Passed checks had a count of Drift checks "
    "that exceeded the count of Leak checks?",
    "group entity; qualify n1(rows(p1)) and rows(p2)>rows(p3); report groups",
)
COUNTS_FILTERED_PLAN = dict(
    steps=[
        [
            "group",
            ["entity"],
            {"v0": ["count_if", PASSED], "v1": ["count_if", DRIFT], "v2": ["count_if", LEAK]},
        ],
        ["filter", ["and", ["ge", "v0", 2], ["gt", "v1", "v2"]]],
    ],
    result=["distinct", "entity"],
)
# Rows kept to one state, then a conditional count of another state on them: forced to zero.
FORCED_ZERO = dict(
    steps=[
        ["filter", DRIFT],
        ["group", ["entity"], {"v0": ["count"], "v1": ["count_if", LEAK]}],
        ["filter", ["gt", "v0", "v1"]],
    ],
    result=["distinct", "entity"],
)
RIDGE = ["eq", "area", ["place", "Ridge"]]
# Valid counterparts: shared scoping of the same value, a condition of another field, a window
# whose aggregate is read before a later filter, and operands placed independently.
SHARED_SCOPE = dict(
    steps=[
        ["filter", DRIFT],
        ["group", ["entity"], {"v0": ["count_if", DRIFT]}],
        ["filter", ["ge", "v0", 2]],
    ],
    result=["distinct", "entity"],
)
OTHER_FIELD = dict(
    steps=[
        ["filter", RIDGE],
        ["group", ["entity"], {"v0": ["count_if", DRIFT]}],
        ["filter", ["ge", "v0", 2]],
    ],
    result=["distinct", "entity"],
)
WINDOW_THEN_FILTER = dict(
    steps=[
        ["window", ["entity"], {"v0": ["min", ["if", DRIFT, "day"]]}],
        ["filter", ["and", LEAK, ["gt", "day", "v0"]]],
    ],
    result=["count"],
)
INDEPENDENT = COUNTS_PLAN

# A signed magnitude: below -100 cents, never "below 0 and above 100" (no value is both).
SIGNED = (53, "What is the total adjustment of checks with a negative adjustment of more than 100 cents?")
SIGNED_PLAN = dict(steps=[["filter", ["lt", "cents", -100]]], result=["sum", "cents"])
SIGNED_WRONG = dict(
    steps=[["filter", ["and", ["lt", "cents", 0], ["gt", "cents", 100]]]], result=["sum", "cents"]
)
# Counterexamples: no entity is qualified per day, or no day is written.
PEAK_DAY = (53, "What is the highest number of Drift checks recorded on the same day?")
PEAK_DAY_PLAN = dict(
    steps=[["group", ["day"], {"v0": ["count_if", DRIFT]}], ["group", [], {"v1": ["max", "v0"]}]],
    result=["sum", "v1"],
)
NOT_DAILY = (53, "How many weather stations recorded at least 2 Drift checks?")

# (domain, question, a fact the abstain request must list, a word it must never list)
GAPS = (
    # Equipment a job needs, written apart from any released noun.
    (52, "How many work orders required a crane?", "crane", None),
    # An unreleased date implied by an adjective, after a temporal cue.
    (
        52,
        "How many Cancelled operations happened after a rescheduled appointment?",
        "rescheduled appointment",
        None,
    ),
    # An unsupported calculation is never a missing fact.
    (51, "What is the average dye cost of Tinted treatments?", None, "average"),
    (51, "What is the dye cost variance?", None, "variance"),
)

# (domain, question, program, plan) of every wording the span route must offer.
FAMILIES = (
    *((d, q, text, PEAK_PLAN) for d, q, text in PEAK),
    *((d, q, text, SCOPED_PLAN) for d, q, text in SCOPED),
    *((d, q, text, COMPARED_PLAN) for d, q, text in COMPARED),
    *((d, q, text, ABSENT_PLAN) for d, q, text in ABSENT),
    *((d, q, text, DIFFERENCE_PLAN) for d, q, text in DIFFERENCE),
)

# Wording whose construction is refused before grounding: order, sign or operands not written.
CANON_REFUSED = (
    (
        51,
        "What is the difference between the number of Tinted treatments and the number of Rinsed treatments?",
    ),
    (
        51,
        "What is the difference between the number of Tinted treatments and the number of Rinsed "
        "treatments recorded at Amber?",
    ),
)

# Wording that grounds but that the frame must refuse, each for one named reason.
REFUSED = (
    # A ranking cue is not a role of the frame.
    (51, "How many fabric batches with at least 2 Tinted treatments had their first treatment at Amber?"),
    # Kept ties belong to a ranking.
    (53, "What is the total adjustment of each station's last check, keeping ties?"),
    # "and" between two values of one kind may pool them or ask for both.
    (
        52,
        "How many work orders in Basin had a Completed and Cancelled operation, at least 2 Paused "
        "operations and a Queued operation at Pulley?",
    ),
    # A parent region inside a row condition.
    (
        52,
        "How many work orders had a Cancelled operation in Basin, at least 2 Completed operations "
        "and a Paused operation at Pulley?",
    ),
    # A place between the entity and its clause may restrict rows or entities.
    (
        51,
        "How many fabric batches at Amber with at least 2 Fixed treatments had more Tinted treatments "
        "than Rinsed treatments?",
    ),
    # A distinct cue after the comparison would be dropped.
    (
        51,
        "How many fabric batches with at least 2 Fixed treatments had more Tinted treatments "
        "than Rinsed treatments on different days?",
    ),
    # The two sides of a difference name different units.
    (51, "How many more Tinted treatments than dye cost were recorded?"),
    # A predicate inside the first operand: whether Amber restricts B too is not written.
    (51, "How many more Tinted treatments were recorded at Amber than Rinsed treatments?"),
    # "each" may ask for one number per entity; a frame never sums such a list.
    (
        51,
        "For each fabric batch with at least 2 Tinted treatments, "
        "what is the total dye cost of Rinsed treatments minus Fixed treatments?",
    ),
)

# Time-ordered relations between two event classes, anchored per entity on its first or last
# matching event. Plans follow synth_lower: the anchor is a per-entity window, then the
# reported rows compare their day with it. An entity without an anchor event is never counted.
_FIRST_DRIFT = {"v0": ["min", ["if", DRIFT, "day"]]}
ORDERED = (
    (
        53,
        "How many Leak checks were recorded after each weather station's first Drift check?",
        "report rows(p1 and day>first(p2))",
        dict(
            steps=[["window", ["entity"], _FIRST_DRIFT], ["filter", ["and", LEAK, ["gt", "day", "v0"]]]],
            result=["count"],
        ),
    ),
    # Inclusive: a Leak check on the anchor day itself is counted.
    (
        53,
        "How many Leak checks were recorded on or after each weather station's first Drift check?",
        "report rows(p1 and day>=first(p2))",
        dict(
            steps=[["window", ["entity"], _FIRST_DRIFT], ["filter", ["and", LEAK, ["ge", "day", "v0"]]]],
            result=["count"],
        ),
    ),
    # Before the last anchor event.
    (
        53,
        "How many Leak checks were recorded before each weather station's last Drift check?",
        "report rows(p1 and day<last(p2))",
        dict(
            steps=[
                ["window", ["entity"], {"v0": ["max", ["if", DRIFT, "day"]]}],
                ["filter", ["and", LEAK, ["lt", "day", "v0"]]],
            ],
            result=["count"],
        ),
    ),
    # A predicate on the reported side, summed.
    (
        53,
        "What is the total adjustment of Leak checks at Ridge recorded after each weather station's "
        "first Drift check?",
        "report sum(cents,p1 and p2 and day>first(p3))",
        dict(
            steps=[
                ["window", ["entity"], _FIRST_DRIFT],
                ["filter", ["and", LEAK, RIDGE, ["gt", "day", "v0"]]],
            ],
            result=["sum", "cents"],
        ),
    ),
    # A predicate on the anchor side: only a costly Drift check anchors.
    (
        53,
        "How many Leak checks were recorded after each weather station's first Drift check costing more "
        "than 100 cents?",
        "report rows(p1 and day>first(p2 and n1(cents)))",
        dict(
            steps=[
                ["window", ["entity"], {"v0": ["min", ["if", ["and", DRIFT, ["gt", "cents", 100]], "day"]]}],
                ["filter", ["and", LEAK, ["gt", "day", "v0"]]],
            ],
            result=["count"],
        ),
    ),
    # Composed with another condition of the entity (more than the bounded builder places).
    (
        53,
        "How many weather stations with at least 2 Passed checks had a Leak check after their first "
        "Drift check?",
        "group entity; qualify n1(rows(p1)) and any(p2 and day>first(p3)); report groups",
        dict(
            steps=[
                ["window", ["entity"], {"v1": ["min", ["if", DRIFT, "day"]]}],
                [
                    "group",
                    ["entity"],
                    {"v0": ["count_if", PASSED], "v2": ["count_if", ["and", LEAK, ["gt", "day", "v1"]]]},
                ],
                ["filter", ["and", ["ge", "v0", 2], ["ge", "v2", 1]]],
            ],
            result=["distinct", "entity"],
        ),
    ),
    # A count of later events per entity.
    (
        53,
        "Count weather stations that recorded at least 2 Leak checks after their first Drift check.",
        "group entity; qualify n1(rows(p1 and day>first(p2))); report groups",
        dict(
            steps=[
                ["window", ["entity"], _FIRST_DRIFT],
                ["group", ["entity"], {"v1": ["count_if", ["and", LEAK, ["gt", "day", "v0"]]]}],
                ["filter", ["ge", "v1", 2]],
            ],
            result=["distinct", "entity"],
        ),
    ),
)
# Other wordings of the same anchored relations: an event-day phrase on either side, and an
# ownership ending ("of each station") instead of a possessive owner.
ORDERED_VARIANTS = (
    (
        53,
        "How many Leak checks were recorded after the day of each weather station's first Drift check?",
        ORDERED[0][2],
        ORDERED[0][3],
    ),
    (
        53,
        "How many Leak checks were recorded after the first Drift check of each weather station?",
        ORDERED[0][2],
        ORDERED[0][3],
    ),
    (
        53,
        "How many Leak checks were recorded on days after the first Drift check of each weather station?",
        ORDERED[0][2],
        ORDERED[0][3],
    ),
    (
        53,
        "How many Leak checks were recorded on or after each weather station's first Drift check date?",
        ORDERED[1][2],
        ORDERED[1][3],
    ),
    (
        53,
        "How many Leak checks were recorded before the last Drift check of each weather station?",
        ORDERED[2][2],
        ORDERED[2][3],
    ),
)
# The same anchored relation without its ordering: refused by the "order" obligation.
UNORDERED = dict(steps=[["filter", LEAK]], result=["count"])

# A parent total qualified by a child count: each qualifying parent's amount once.
PARENT_TOTAL = (
    (
        52,
        "What is the total authorised amount of work orders that had at least 2 Completed operations?",
        "group entity; qualify n1(rows(p1)); report budget",
        dict(
            grain="parent",
            rollup={"v0": ["count_if", COMPLETED]},
            steps=[["filter", ["ge", "v0", 2]]],
            result=["sum", "budget"],
        ),
    ),
    (
        52,
        "For work orders with at least 2 Completed operations, what is the total authorised amount?",
        "group entity; qualify n1(rows(p1)); report budget",
        dict(
            grain="parent",
            rollup={"v0": ["count_if", COMPLETED]},
            steps=[["filter", ["ge", "v0", 2]]],
            result=["sum", "budget"],
        ),
    ),
    # Zero qualifying children, in a parent region: parents with no operation at all qualify.
    (
        52,
        "What is the total authorised amount of work orders in Basin that had no Cancelled operation?",
        "group entity; qualify p1 and none(p2); report budget",
        dict(
            grain="parent",
            rollup={"v0": ["count_if", CANCELLED]},
            steps=[["filter", ["and", BASIN, ["eq", "v0", 0]]]],
            result=["sum", "budget"],
        ),
    ),
    # No children at all.
    (
        52,
        "What is the total authorised amount of work orders with no operations?",
        "group entity; qualify n1(rows); report budget",
        dict(
            grain="parent",
            rollup={"v0": ["count"]},
            steps=[["filter", ["eq", "v0", 0]]],
            result=["sum", "budget"],
        ),
    ),
)
# Semantics-preserving variants of parent sums: a stated once-per-parent count, a child amount
# threshold in the qualifying condition, and a child amount threshold on the reported side.
PARENT_VARIANTS = (
    (
        52,
        "What is the total authorised amount of work orders that had at least 2 Completed operations? "
        "Count each work order once.",
        PARENT_TOTAL[0][2],
        PARENT_TOTAL[0][3],
    ),
    (
        52,
        "What is the total authorised amount of work orders with a Completed operation costing more "
        "than 5000 cents?",
        "group entity; qualify any(p1 and n1(cents)); report budget",
        dict(
            grain="parent",
            rollup={"v0": ["count_if", ["and", COMPLETED, ["gt", "cents", 5000]]]},
            steps=[["filter", ["ge", "v0", 1]]],
            result=["sum", "budget"],
        ),
    ),
    (
        52,
        "What is the total charge of Completed operations costing more than 5000 cents for work orders "
        "with at least 2 Cancelled operations?",
        "group entity; qualify n2(rows(p2)); report sum(cents,p1 and n1(cents))",
        dict(
            grain="parent",
            rollup={
                "v0": ["count_if", CANCELLED],
                "v1": ["sum", ["if", ["and", COMPLETED, ["gt", "cents", 5000]], "cents", 0]],
            },
            steps=[["filter", ["ge", "v0", 2]]],
            result=["sum", "v1"],
        ),
    ),
)
# A parent amount summed over child rows: counted once per child, refused by "parent-once".
FANNED_OUT = dict(
    grain="detail",
    steps=[["filter", COMPLETED]],
    result=["sum", "budget"],
)

# Near-misses: (domain, question, the machine-readable reason composition must record).
TEMPORAL_REFUSED = (
    # Whether a station with no Drift check at all has "no Leak check after its first" is not written.
    (
        53,
        "How many weather stations had no Leak check after their first Drift check?",
        "frame:anchor-under-absence",
    ),
    # "the same station" and a pronoun owner in an ending are not read by the shared ownership check.
    (
        53,
        "How many Leak checks were recorded after the first Drift check of the same weather station?",
        "frame:anchor-same-owner",
    ),
    (
        53,
        "How many Leak checks were recorded after the first Drift check of their weather station?",
        "frame:anchor-owner-not-each",
    ),
    # "a day after" may be an offset of exactly one day.
    (
        53,
        "How many weather stations had a Leak check a day after their first Drift check?",
        "frame:anchor-day-offset",
    ),
    # Counting each parent once restates a parent amount, not a sum of child charges.
    (
        52,
        "What is the total charge of work orders that had at least 2 Completed operations? "
        "Count each work order once.",
        "verify:unit",
    ),
    (
        53,
        "How many weather stations recorded zero Leak checks after their first Drift check?",
        "frame:anchor-under-absence",
    ),
    # A value after the anchor noun may restrict either side.
    (
        53,
        "How many Leak checks were recorded after each weather station's first Drift check at Ridge?",
        "frame:anchor-trailing-value",
    ),
    # "since" is strict or inclusive depending on usage.
    (
        53,
        "How many Leak checks were recorded since each weather station's first Drift check?",
        "frame:temporal-unclear-strictness",
    ),
    # An anchor needs its first or last event.
    (53, "How many Leak checks were recorded after a Drift check?", "frame:anchor-without-first-or-last"),
    # The parent's own day is not a released field of this path.
    (
        52,
        "How many work orders had a Cancelled operation after their request day?",
        "unsupported-field:parent-day",
    ),
)

# A child day against its own parent's opening day, as an inherited route may compute it with
# the released difference ["days", start, end] (end minus start). (domain, question, cue).
PARENT_DAY = (
    (52, "How many Cancelled operations happened after their work order's request day?", "after"),
    (52, "How many Cancelled operations happened on or after their work order's request day?", "on or after"),
    (52, "How many Cancelled operations happened before their work order's request day?", "before"),
    (52, "How many Cancelled operations happened later than their work order's request day?", "after"),
)
# The same relation in wording an older route reads; at least one of these must reach a plan.
PARENT_DAY_PUBLIC = (
    (52, "How many operations were logged after the request date?", "after"),
    (52, "How many operations were logged on or after the request date?", "on or after"),
    (52, "How many operations were logged before the request date?", "before"),
)

# Earlier developer routes whose exact plans must stay reachable: (domain, question, module).
DEVELOPER = (
    (
        51,
        "How many batches had a Rinsed treatment within 3 calendar days after their first Tinted treatment?",
        "relation",
    ),
    (
        52,
        "Of the work orders opened in the 8 days starting with the earliest request day, how many had "
        "their last Paused operation exactly 2 days after opening?",
        "time",
    ),
)

# (domain, question, anchor spec, the days d = event day - anchor day the wording admits).
# None in an allowed set stands for "and every later day"; sets are compared on a scan range.
ANCHORED_CUES = (
    (
        53,
        "How many Leak checks were recorded on the day after each weather station's first Drift check?",
        "min",
        [{1}],
    ),
    (
        53,
        "How many Leak checks were recorded on the day before each weather station's last Drift check?",
        "max",
        [{-1}],
    ),
    (
        53,
        "How many Leak checks were recorded after each weather station's first Drift check?",
        "min",
        ["after"],
    ),
    (
        53,
        "How many Leak checks were recorded on or after each weather station's first Drift check?",
        "min",
        ["on or after"],
    ),
    (
        53,
        "How many Leak checks were recorded before each weather station's last Drift check?",
        "max",
        ["before"],
    ),
    (
        53,
        "How many Leak checks were recorded exactly 2 days after each weather station's first Drift check?",
        "min",
        [{2}],
    ),
    (
        53,
        "How many Leak checks were recorded within 3 days after each weather station's first Drift check?",
        "min",
        [{1, 2, 3}, {0, 1, 2, 3}],
    ),
    (
        53,
        "How many Leak checks were recorded later than each weather station's first Drift check?",
        "min",
        ["after"],
    ),
    # Two-ended inclusive intervals, a strict upper bound, and the adjacent day in both directions.
    (
        53,
        "How many Leak checks were recorded between 2 and 4 days after each weather station's first "
        "Drift check?",
        "min",
        [{2, 3, 4}],
    ),
    (
        53,
        "How many Leak checks were recorded from 1 through 3 calendar days after each weather "
        "station's first Drift check?",
        "min",
        [{1, 2, 3}],
    ),
    (
        53,
        "How many Leak checks were recorded less than 3 days after each weather station's first Drift check?",
        "min",
        [{1, 2}, {0, 1, 2}],
    ),
    (
        53,
        "How many Leak checks were recorded on the next day after each weather station's first Drift check?",
        "min",
        [{1}],
    ),
    (
        53,
        "How many Leak checks were recorded on the previous day before each weather station's last "
        "Drift check?",
        "max",
        [{-1}],
    ),
    (
        53,
        "How many Leak checks were recorded between 2 and 4 days before each weather station's last "
        "Drift check?",
        "max",
        [{-4, -3, -2}],
    ),
    (
        53,
        "How many Leak checks were recorded within 3 days before each weather station's last Drift check?",
        "max",
        [{-3, -2, -1}, {-3, -2, -1, 0}],
    ),
    (
        53,
        "How many Leak checks were recorded at least 2 days but at most 4 days after each weather "
        "station's first Drift check?",
        "min",
        [{2, 3, 4}],
    ),
)

# "no" over a time-ordered relation: declined on every route (missing anchors are not written).
ABSENT_ORDER = (
    (53, "How many weather stations had no Leak check after their first Drift check?"),
    (53, "How many weather stations never had a Leak check before their last Drift check?"),
    (53, "How many weather stations did not have any Passed check after their first Drift check?"),
)
# The existence of the negation, which answers another question.
ANY_NOT_AFTER = dict(
    steps=[
        ["window", ["entity"], {"v0": ["min", ["if", DRIFT, "day"]]}],
        ["group", ["entity"], {"v1": ["count_if", ["and", ["not", LEAK], ["gt", "day", "v0"]]]}],
        ["filter", ["ge", "v1", 1]],
    ],
    result=["distinct", "entity"],
)
# Ordinary positive control: no absence, the same ordered relation.
PRESENT_ORDER = (53, "How many weather stations had a Leak check after their first Drift check?")

# A population qualified by an ordered pair, with a separate report scope (all checks at Ridge).
SCOPE_QUESTION = (
    53,
    "For weather stations with a Leak check after their first Drift check, how many checks were "
    "recorded at Ridge?",
)
_ANCHOR = ["window", ["entity"], {"v0": ["min", ["if", DRIFT, "day"]]}]
SCOPE_PLAN = dict(
    steps=[
        _ANCHOR,
        [
            "group",
            ["entity"],
            {"v1": ["count_if", ["and", LEAK, ["gt", "day", "v0"]]], "v2": ["count_if", RIDGE]},
        ],
        ["filter", ["ge", "v1", 1]],
    ],
    result=["sum", "v2"],
)
# The qualifier merged into the reported rows: only the Leak checks at Ridge after the anchor.
SCOPE_MERGED = dict(
    steps=[_ANCHOR, ["filter", ["and", RIDGE, LEAK, ["gt", "day", "v0"]]]],
    result=["count"],
)
# Grouped, but the reported rows are still filtered by the qualifier.
SCOPE_FILTERED = dict(
    steps=[
        _ANCHOR,
        ["filter", ["and", LEAK, ["gt", "day", "v0"]]],
        ["group", ["entity"], {"v1": ["count"], "v2": ["count_if", RIDGE]}],
        ["filter", ["ge", "v1", 1]],
    ],
    result=["sum", "v2"],
)

AMBER_PLACE = ["eq", "area", ["place", "Amber"]]


def scope_plan(qbase: list, rbase: list, sep: list, on_q: bool, on_r: bool, pre: bool, agg: str) -> dict:
    """A per-entity threshold and a report, with one separate value placed on either, both or neither
    side, or as a row filter before aggregation (which restricts both)."""
    qualifying = ["and", qbase, sep] if on_q else qbase
    reported = ["and", rbase, sep] if on_r else rbase
    report = ["count_if", reported] if agg == "count" else ["sum", ["if", reported, "cents", 0]]
    steps = [["filter", sep]] if pre else []
    steps += [
        ["group", ["entity"], {"v0": ["count_if", qualifying], "v1": report}],
        ["filter", ["ge", "v0", 2]],
    ]
    return dict(steps=steps, result=["sum", "v1"])


# (domain, question, program, qualifying base, reported base, separate value, its side, report)
# Leading and trailing qualification, the separate value on each side, two released domains.
SCOPE_CASES = (
    (
        53,
        "For weather stations with at least 2 Leak checks at Ridge, how many Leak checks were recorded?",
        "group entity; qualify n1(rows(p1 and p2)); report rows(p1)",
        LEAK,
        LEAK,
        RIDGE,
        "qualify",
        "count",
    ),
    (
        53,
        "For weather stations with at least 2 Leak checks, how many Leak checks were recorded at Ridge?",
        "group entity; qualify n1(rows(p1)); report rows(p1 and p2)",
        LEAK,
        LEAK,
        RIDGE,
        "report",
        "count",
    ),
    (
        53,
        "How many Leak checks were recorded at Ridge by weather stations that had at least 2 Drift checks?",
        "group entity; qualify n1(rows(p3)); report rows(p1 and p2)",
        DRIFT,
        LEAK,
        RIDGE,
        "report",
        "count",
    ),
    (
        51,
        "For fabric batches with at least 2 Tinted treatments at Amber, what is the total dye cost of "
        "Tinted treatments?",
        "group entity; qualify n1(rows(p1 and p2)); report sum(cents,p1)",
        TINTED,
        TINTED,
        AMBER_PLACE,
        "qualify",
        "cents",
    ),
    (
        51,
        "For fabric batches with at least 2 Tinted treatments, what is the total dye cost of Tinted "
        "treatments at Amber?",
        "group entity; qualify n1(rows(p1)); report sum(cents,p1 and p2)",
        TINTED,
        TINTED,
        AMBER_PLACE,
        "report",
        "cents",
    ),
)


def scope_correct(case: tuple) -> dict:
    _, _, _, qbase, rbase, sep, side, agg = case
    return scope_plan(qbase, rbase, sep, side == "qualify", side == "report", False, agg)


# Absence, a universal or a zero-admitting count over an anchor, with passive verbs, alternatives
# and value conditions between the quantifier and the cue, in two released domains.
ABSENT_ORDER_MORE = (
    (53, "How many weather stations had no Leak checks recorded at Ridge after their first Drift check?"),
    (53, "How many weather stations had no Leak or Passed check after their first Drift check?"),
    (53, "How many weather stations had no Leak checks that were recorded after their first Drift check?"),
    (53, "How many weather stations had at most 1 Leak check after their first Drift check?"),
    (52, "How many work orders had no Cancelled operation after their first Completed operation?"),
    (52, "How many work orders had fewer than 2 Paused operations before their last Completed operation?"),
)
# Controls: a positive amount bound at zero, a zero event count in a separate condition, and an
# absence in a separate clause. None of them is absence over the anchor.
PRESENT_CONTROLS = (
    (
        53,
        "How many weather stations had a Leak check costing more than 0 cents after their first Drift check?",
    ),
    (53, "How many weather stations had zero Passed checks and a Leak check after their first Drift check?"),
    (
        53,
        "How many weather stations had no Passed check, and had a Leak check after their first Drift check?",
    ),
)

# A sequence of two conditions: never reduced to co-occurrence.
SEQUENCE = (
    (53, "How many weather stations had at least 2 Drift checks and then a Leak check?"),
    (53, "How many weather stations recorded a Passed check and then a Leak check at Ridge?"),
)
SEQUENCE_TEXT = "group entity; qualify n1(rows(p1)) and any(p2); report groups"
# The same wording without "then": co-occurrence is the right reading and stays reachable.
COOCCUR = (53, "How many weather stations had at least 2 Drift checks and a Leak check?")
COOCCUR_PLAN = dict(
    steps=[
        ["group", ["entity"], {"v0": ["count_if", DRIFT], "v1": ["count_if", LEAK]}],
        ["filter", ["and", ["ge", "v0", 2], ["ge", "v1", 1]]],
    ],
    result=["distinct", "entity"],
)


def parent_day(test: list) -> dict:
    """A detail-grain count of Cancelled operations with one day condition."""
    return dict(grain="detail", steps=[["filter", ["and", CANCELLED, test]]], result=["count"])


_OPENED_TO_DAY = ["days", "opened", "day"]
_DAY_TO_OPENED = ["days", "day", "opened"]
# For each cue, the direct conditions that state it exactly, and those that do not.
PARENT_DAY_RIGHT = {
    "after": [
        ["ge", _OPENED_TO_DAY, 1],
        ["gt", _OPENED_TO_DAY, 0],
        ["le", _DAY_TO_OPENED, -1],
        ["le", 1, _OPENED_TO_DAY],
    ],
    "on or after": [["ge", _OPENED_TO_DAY, 0], ["le", _DAY_TO_OPENED, 0], ["gt", _OPENED_TO_DAY, -1]],
    "before": [["le", _OPENED_TO_DAY, -1], ["lt", _OPENED_TO_DAY, 0], ["ge", _DAY_TO_OPENED, 1]],
}
PARENT_DAY_WRONG = {
    # Lost strictness, wrong direction, a two-sided window, and an unrelated difference.
    "after": [
        ["ge", _OPENED_TO_DAY, 0],
        ["le", _OPENED_TO_DAY, -1],
        ["eq", _OPENED_TO_DAY, 1],
        ["ge", ["days", "day", "day"], 1],
    ],
    # Added strictness, and the wrong direction.
    "on or after": [["ge", _OPENED_TO_DAY, 1], ["le", _OPENED_TO_DAY, 0]],
    "before": [["le", _OPENED_TO_DAY, 0], ["ge", _OPENED_TO_DAY, 1]],
}

# Clause boundaries without trusted punctuation. Each scope question (by its SCOPE_CASES index)
# with its clause mark omitted, replaced by a semicolon, without the final mark, or with a comma
# added before a trailing population: the same frame, program and correct plan.
PUNCTUATION = (
    (0, "For weather stations with at least 2 Leak checks at Ridge how many Leak checks were recorded?"),
    (1, "For weather stations with at least 2 Leak checks how many Leak checks were recorded at Ridge?"),
    (1, "For weather stations with at least 2 Leak checks; how many Leak checks were recorded at Ridge?"),
    (1, "For weather stations with at least 2 Leak checks how many Leak checks were recorded at Ridge"),
    (
        2,
        "How many Leak checks were recorded at Ridge, by weather stations that had at least 2 Drift checks?",
    ),
    (
        3,
        "For fabric batches with at least 2 Tinted treatments at Amber what is the total dye cost of "
        "Tinted treatments?",
    ),
    (
        4,
        "For fabric batches with at least 2 Tinted treatments what is the total dye cost of Tinted "
        "treatments at Amber?",
    ),
)
# Other families, three domains: (domain, the punctuated question, the same question unpunctuated).
# A list comma inside the population clause stays; only the separating mark is gone.
UNPUNCTUATED = (
    (
        51,
        SCOPED[0][1],
        "For fabric batches with at least 2 Tinted treatments "
        "what is the total dye cost of Rinsed treatments minus Fixed treatments?",
    ),
    (
        53,
        PEAK[1][1],
        "Among weather stations that recorded at least 2 Drift checks, a Leak check at Ridge "
        "and a Passed check at Marsh what is the largest total adjustment?",
    ),
    (
        52,
        "For work orders with at least 2 Completed operations, what is the total authorised amount?",
        "For work orders with at least 2 Completed operations what is the total authorised amount?",
    ),
    (
        51,
        SCOPED[1][1],
        "What is the total dye cost of Rinsed treatments minus Fixed treatments, "
        "for fabric batches with at least 2 Tinted treatments?",
    ),
)
# No supported head opening after the population clause: no wh-word and no opening cue, so which
# words close the clause is not proven. The boundary binds: only an independent proof passes.
NO_BOUNDARY = (
    (53, "For weather stations with at least 2 Leak checks the total adjustment of Drift checks?"),
    (51, "For fabric batches with at least 2 Tinted treatments the total dye cost of Rinsed treatments?"),
)
# A closed neutral verb as the clause connective, outside the frame's listed openers.
CONNECTIVE = (53, "How many weather stations showed at least 2 Drift checks and a Leak check at Ridge?")
CONNECTIVE_TEXT = "group entity; qualify n1(rows(p1)) and any(p2 and p3); report groups"
CONNECTIVE_PLAN = dict(
    steps=[
        ["group", ["entity"], {"v0": ["count_if", DRIFT], "v1": ["count_if", ["and", LEAK, RIDGE]]}],
        ["filter", ["and", ["ge", "v0", 2], ["ge", "v1", 1]]],
    ],
    result=["distinct", "entity"],
)
# Wrong placements of the same roles: the place moved to the count, dropped, or kept before both.
CONNECTIVE_WRONG = (
    dict(
        steps=[
            ["group", ["entity"], {"v0": ["count_if", ["and", DRIFT, RIDGE]], "v1": ["count_if", LEAK]}],
            ["filter", ["and", ["ge", "v0", 2], ["ge", "v1", 1]]],
        ],
        result=["distinct", "entity"],
    ),
    dict(
        steps=[
            ["group", ["entity"], {"v0": ["count_if", DRIFT], "v1": ["count_if", LEAK]}],
            ["filter", ["and", ["ge", "v0", 2], ["ge", "v1", 1]]],
        ],
        result=["distinct", "entity"],
    ),
    dict(
        steps=[
            ["filter", RIDGE],
            ["group", ["entity"], {"v0": ["count_if", DRIFT], "v1": ["count_if", LEAK]}],
            ["filter", ["and", ["ge", "v0", 2], ["ge", "v1", 1]]],
        ],
        result=["distinct", "entity"],
    ),
)
# A per-entity total qualifies the entities, and a separate status restricts the reported total.
TOTALLED = (
    53,
    "What is the total adjustment of Drift checks for weather stations whose total adjustment of "
    "Leak checks exceeded 500 cents?",
)
TOTALLED_TEXT = "group entity; qualify n1(sum(cents,p2)); report sum(cents,p1)"
TOTALLED_PLAN = dict(
    steps=[
        [
            "group",
            ["entity"],
            {"v0": ["sum", ["if", LEAK, "cents", 0]], "v1": ["sum", ["if", DRIFT, "cents", 0]]},
        ],
        ["filter", ["gt", "v0", 500]],
    ],
    result=["sum", "v1"],
)
# The inherited composition's errors: the reported status moved into the qualifying total with an
# unfiltered report, an unfiltered report alone, a grouping by place, and one costly row instead of
# a total.
TOTALLED_WRONG = (
    dict(
        steps=[
            [
                "group",
                ["entity"],
                {"v0": ["sum", ["if", ["and", LEAK, DRIFT], "cents", 0]], "v1": ["sum", "cents"]},
            ],
            ["filter", ["gt", "v0", 500]],
        ],
        result=["sum", "v1"],
    ),
    dict(
        steps=[
            ["group", ["entity"], {"v0": ["sum", ["if", LEAK, "cents", 0]], "v1": ["sum", "cents"]}],
            ["filter", ["gt", "v0", 500]],
        ],
        result=["sum", "v1"],
    ),
    dict(
        steps=[
            [
                "group",
                ["area"],
                {"v0": ["sum", ["if", LEAK, "cents", 0]], "v1": ["sum", ["if", DRIFT, "cents", 0]]},
            ],
            ["filter", ["gt", "v0", 500]],
        ],
        result=["sum", "v1"],
    ),
    dict(
        steps=[
            [
                "group",
                ["entity"],
                {
                    "v0": ["count_if", ["and", LEAK, ["gt", "cents", 500]]],
                    "v1": ["sum", ["if", DRIFT, "cents", 0]],
                },
            ],
            ["filter", ["ge", "v0", 1]],
        ],
        result=["sum", "v1"],
    ),
)
# A place between the entity and its clause: the population is qualified but its roles are not
# read, so no plan from any wire proves its obligations.
UNREAD_POPULATION = (
    51,
    "How many fabric batches at Amber with at least 2 Tinted treatments had a Rinsed treatment?",
)
# Anchored day windows (opt-in): a bounded distance after or before each entity's anchor event.
WINDOWS = (
    (
        53,
        "How many weather stations had a Leak check within 3 days after their first Drift check?",
        "group entity; qualify any(p1 and day>first(p2) within n1); report groups",
        ["le", ["days", "v0", "day"], 3],
    ),
    (
        53,
        "How many Leak checks were recorded 2 days after each weather station's first Drift check?",
        "report rows(p1 and day>first(p2) within n1)",
        ["eq", ["days", "v0", "day"], 2],
    ),
    (
        51,
        "How many Rinsed treatments were recorded at least 5 days after each fabric batch's first "
        "Tinted treatment?",
        "report rows(p1 and day>first(p2) within n1)",
        ["ge", ["days", "v0", "day"], 5],
    ),
    (
        52,
        "How many Completed operations were logged within 4 days before each work order's last "
        "Paused operation?",
        "report rows(p1 and day<last(p2) within n1)",
        ["le", ["days", "day", "v0"], 4],
    ),
)
# A daily threshold whose counted events each meet an amount: the SAME events, per entity and day.
DAILY_SAME = (
    53,
    "How many weather stations had a day with at least 2 Drift checks costing more than 100 cents?",
)
_COSTLY = ["gt", "cents", 100]
DAILY_SAME_RIGHT = (
    dict(
        steps=[
            ["group", ["entity", "day"], {"v0": ["count_if", ["and", DRIFT, _COSTLY]]}],
            ["filter", ["ge", "v0", 2]],
        ],
        result=["distinct", "entity"],
    ),
    # The amount distributed into a row filter first: the only clause states it, and an entity-day
    # without such rows cannot reach 2.
    dict(
        steps=[
            ["filter", _COSTLY],
            ["group", ["day", "entity"], {"v0": ["count_if", DRIFT]}],
            ["filter", ["gt", "v0", 1]],
        ],
        result=["distinct", "entity"],
    ),
)
DAILY_SAME_WRONG = (
    # Events counted, and separately at least one expensive event.
    dict(
        steps=[
            ["group", ["entity", "day"], {"v0": ["count_if", DRIFT], "v1": ["count_if", _COSTLY]}],
            ["filter", ["and", ["ge", "v0", 2], ["ge", "v1", 1]]],
        ],
        result=["distinct", "entity"],
    ),
    # The sum of the charges compared instead of each event's amount.
    dict(
        steps=[
            [
                "group",
                ["entity", "day"],
                {"v0": ["count_if", DRIFT], "v1": ["sum", ["if", DRIFT, "cents", 0]]},
            ],
            ["filter", ["and", ["ge", "v0", 2], ["gt", "v1", 100]]],
        ],
        result=["distinct", "entity"],
    ),
    # Across all days of the entity.
    dict(
        steps=[
            ["group", ["entity"], {"v0": ["count_if", ["and", DRIFT, _COSTLY]]}],
            ["filter", ["ge", "v0", 2]],
        ],
        result=["distinct", "entity"],
    ),
    # The amount's direction reversed.
    dict(
        steps=[
            ["group", ["entity", "day"], {"v0": ["count_if", ["and", DRIFT, ["lt", "cents", 100]]]}],
            ["filter", ["ge", "v0", 2]],
        ],
        result=["distinct", "entity"],
    ),
    # Entity-days reported instead of entities.
    dict(
        steps=[
            ["group", ["entity", "day"], {"v0": ["count_if", ["and", DRIFT, _COSTLY]]}],
            ["filter", ["ge", "v0", 2]],
        ],
        result=["count"],
    ),
)
# The same meaning written as programs: the two correct forms and the two wrong ones.
DAILY_SAME_TEXTS = (
    "group entity+day; qualify n1(rows(p1 and n2(cents))); report distinct(entity)",
    "keep n2(cents); group entity+day; qualify n1(rows(p1)); report distinct(entity)",
)
DAILY_SAME_WRONG_TEXTS = (
    "group entity+day; qualify n1(rows(p1)) and any(n2(cents)); report distinct(entity)",
    "group entity+day; qualify n1(rows(p1)) and n2(sum(cents,p1)); report distinct(entity)",
)
# A threshold written only on the reported events: it never limits which entities qualify.
REPORT_THRESHOLD = (
    53,
    "How many Drift checks costing more than 100 cents were recorded by weather stations that had "
    "at least 2 Leak checks?",
)
REPORT_THRESHOLD_PLAN = dict(
    steps=[
        [
            "group",
            ["entity"],
            {"v0": ["count_if", LEAK], "v1": ["count_if", ["and", DRIFT, _COSTLY]]},
        ],
        ["filter", ["ge", "v0", 2]],
    ],
    result=["sum", "v1"],
)


def report_threshold(qualify: list, report: list, pre: list | None = None) -> dict:
    """The REPORT_THRESHOLD shape with the given qualifying and reported predicates."""
    steps: list = [["filter", pre]] if pre is not None else []
    steps += [
        ["group", ["entity"], {"v0": ["count_if", qualify], "v1": ["count_if", report]}],
        ["filter", ["ge", "v0", 2]],
    ]
    return dict(steps=steps, result=["sum", "v1"])


REPORT_THRESHOLD_WRONG = (
    # The report's threshold as a row filter before aggregation (it changes who qualifies).
    report_threshold(LEAK, DRIFT, _COSTLY),
    # Moved to the qualifying count, or applied on both sides.
    report_threshold(["and", LEAK, _COSTLY], DRIFT),
    report_threshold(["and", LEAK, _COSTLY], ["and", DRIFT, _COSTLY]),
    # Dropped, negated, reversed, or signed the other way.
    report_threshold(LEAK, DRIFT),
    report_threshold(LEAK, ["and", DRIFT, ["not", _COSTLY]]),
    report_threshold(LEAK, ["and", DRIFT, ["lt", "cents", 100]]),
    report_threshold(LEAK, ["and", DRIFT, ["gt", "cents", -100]]),
    # The shared status missing or negated in the report.
    report_threshold(LEAK, _COSTLY),
    report_threshold(LEAK, ["and", ["not", DRIFT], _COSTLY]),
)
# Typed day windows (opt-in), two-sided, inclusive and adjacent, in three domains:
# (domain, question, program, the days d = event day - anchor day the wording admits).
WINDOW_RANGES = (
    (
        53,
        "How many Leak checks were recorded between 2 and 4 days after each weather station's first "
        "Drift check?",
        "report rows(p1 and day>first(p2) within n1 to n2)",
        frozenset({2, 3, 4}),
    ),
    (
        51,
        "How many fabric batches had a Rinsed treatment from 1 through 3 days after their first "
        "Tinted treatment?",
        "group entity; qualify any(p1 and day>first(p2) within n1 to n2); report groups",
        frozenset({1, 2, 3}),
    ),
    (
        52,
        "How many Completed operations were logged between 2 and 5 days before each work order's "
        "last Paused operation?",
        "report rows(p1 and day<last(p2) within n1 to n2)",
        frozenset({-5, -4, -3, -2}),
    ),
    (
        53,
        "How many Leak checks were recorded at least 1 day but at most 3 days after each weather "
        "station's first Drift check?",
        "report rows(p1 and day>first(p2) within n1 to n2)",
        frozenset({1, 2, 3}),
    ),
    (
        53,
        "How many Leak checks were recorded within 3 days on or after each weather station's first "
        "Drift check?",
        "report rows(p1 and day>=first(p2) within n1)",
        frozenset({0, 1, 2, 3}),
    ),
    (
        53,
        "How many Leak checks were recorded within 1 day on or after each weather station's first "
        "Drift check?",
        "report rows(p1 and day>=first(p2) within n1)",
        frozenset({0, 1}),
    ),
    (
        53,
        "How many Leak checks were recorded within 1 day after each weather station's first Drift check?",
        "report rows(p1 and day>first(p2) within n1)",
        frozenset({1}),
    ),
    (
        53,
        "How many Leak checks were recorded on the next day after each weather station's first Drift check?",
        "report rows(p1 and day>first(p2) within n1)",
        frozenset({1}),
    ),
    (
        53,
        "How many Leak checks were recorded on the previous day before each weather station's last "
        "Drift check?",
        "report rows(p1 and day<last(p2) within n1)",
        frozenset({-1}),
    ),
    (
        51,
        "How many fabric batches had at least 2 Rinsed treatments within 4 days on or before their "
        "last Tinted treatment?",
        "group entity; qualify n1(rows(p1 and day<=last(p2) within n2)); report groups",
        frozenset({0, -1, -2, -3, -4}),
    ),
)
# An absence over a window: whether an entity without any anchor qualifies is not written.
WINDOW_ABSENT = (
    53,
    "How many weather stations had no Leak check within 3 days after their first Drift check?",
)
# A qualified population relative to its parent's own request day, as an earlier route computes it.
PARENT_DAY_QUALIFIED = (52, "How many work orders had a Cancelled operation after their request day?")
PARENT_DAY_QUALIFIED_RIGHT = dict(
    grain="parent",
    rollup={"v0": ["max", ["if", CANCELLED, "day"]]},
    steps=[["filter", ["gt", "v0", "opened"]]],
    result=["count"],
)
PARENT_DAY_QUALIFIED_WRONG = (
    # Before instead of after, and another status.
    dict(PARENT_DAY_QUALIFIED_RIGHT, steps=[["filter", ["lt", "v0", "opened"]]]),
    dict(PARENT_DAY_QUALIFIED_RIGHT, rollup={"v0": ["max", ["if", COMPLETED, "day"]]}),
)
# A per-event number written only in the qualifying clause: it never restricts the report.
# (domain, question, correct plan, the wrong prefilter reading), for two reported measures.
QUALIFIER_THRESHOLD = (
    (
        53,
        "How many Leak checks were recorded by weather stations that had at least 2 Drift checks "
        "costing more than 100 cents?",
        dict(
            steps=[
                [
                    "group",
                    ["entity"],
                    {"v0": ["count_if", ["and", DRIFT, _COSTLY]], "v1": ["count_if", LEAK]},
                ],
                ["filter", ["ge", "v0", 2]],
            ],
            result=["sum", "v1"],
        ),
        dict(
            steps=[
                ["filter", _COSTLY],
                ["group", ["entity"], {"v0": ["count_if", DRIFT], "v1": ["count_if", LEAK]}],
                ["filter", ["ge", "v0", 2]],
            ],
            result=["sum", "v1"],
        ),
    ),
    (
        53,
        "What is the total adjustment of Leak checks for weather stations with at least 2 Drift "
        "checks costing more than 100 cents?",
        dict(
            steps=[
                [
                    "group",
                    ["entity"],
                    {
                        "v0": ["count_if", ["and", DRIFT, _COSTLY]],
                        "v1": ["sum", ["if", LEAK, "cents", 0]],
                    },
                ],
                ["filter", ["ge", "v0", 2]],
            ],
            result=["sum", "v1"],
        ),
        dict(
            steps=[
                ["filter", _COSTLY],
                [
                    "group",
                    ["entity"],
                    {"v0": ["count_if", DRIFT], "v1": ["sum", ["if", LEAK, "cents", 0]]},
                ],
                ["filter", ["ge", "v0", 2]],
            ],
            result=["sum", "v1"],
        ),
    ),
)
# A negation separated from its place by a preposition: "not at Ridge".
NEGATED_PLACE = (53, "How many weather stations had at least 2 Leak checks not at Ridge?")


def leak_count(place: list) -> dict:
    return dict(
        steps=[
            ["group", ["entity"], {"v0": ["count_if", ["and", LEAK, place]]}],
            ["filter", ["ge", "v0", 2]],
        ],
        result=["distinct", "entity"],
    )


# Day ranges with an explicit endpoint modifier before, inside or after the range.
# (domain, question, program, the days d = event day - anchor day the wording admits)
ENDPOINT_RANGES = (
    (
        53,
        "How many Leak checks were recorded between 2 and 4 days after each weather station's first "
        "Drift check, inclusive?",
        "report rows(p1 and day>first(p2) within n1 to n2)",
        frozenset({2, 3, 4}),
    ),
    (
        51,
        "How many fabric batches had a Rinsed treatment between 1 and 3 days inclusive after their "
        "first Tinted treatment?",
        "group entity; qualify any(p1 and day>first(p2) within n1 to n2); report groups",
        frozenset({1, 2, 3}),
    ),
    (
        52,
        "How many Completed operations were logged from 2 to 5 days before each work order's last "
        "Paused operation, both endpoints included?",
        "report rows(p1 and day<last(p2) within n1 to n2)",
        frozenset({-5, -4, -3, -2}),
    ),
    (
        53,
        "How many Leak checks were recorded inclusively between 1 and 2 days after each weather "
        "station's first Drift check?",
        "report rows(p1 and day>first(p2) within n1 to n2)",
        frozenset({1, 2}),
    ),
    (
        53,
        "How many Leak checks were recorded at least 1 day but no more than 3 days after each "
        "weather station's first Drift check?",
        "report rows(p1 and day>first(p2) within n1 to n2)",
        frozenset({1, 2, 3}),
    ),
)
# An endpoint modifier with nothing it can restate (a one-sided window), or one that excludes an
# endpoint: the range is not the numbers', so nothing is composed.
ENDPOINT_REFUSED = (
    (
        53,
        "How many Leak checks were recorded within 3 days after each weather station's first Drift "
        "check, inclusive?",
    ),
    (
        53,
        "How many Leak checks were recorded between 2 and 4 days after each weather station's first "
        "Drift check, exclusive?",
    ),
)
# A clause relative to the parent's own request day, bounded, as an earlier route computes it.
PARENT_DAY_BOUNDED = (
    52,
    "How many work orders had a Cancelled operation within 3 days after their request day?",
)


def parent_day_bounded(high: int) -> dict:
    return dict(
        grain="parent",
        before=[
            [
                "filter",
                [
                    "and",
                    CANCELLED,
                    ["ge", ["days", "opened", "day"], 1],
                    ["le", ["days", "opened", "day"], high],
                ],
            ]
        ],
        rollup={"v0": ["count"]},
        steps=[["filter", ["ge", "v0", 1]]],
        result=["count"],
    )


# Two asking words: the head boundary is ambiguous and no frame is read.
TWO_ASKS = (
    (
        53,
        "For weather stations with at least 2 Leak checks how many Drift checks what is the total "
        "adjustment?",
    ),
)
