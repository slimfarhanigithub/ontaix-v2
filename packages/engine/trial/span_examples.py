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
