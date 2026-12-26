"""Independent development examples for the synthesis path. No model, database or holdout text.

Every question is invented for QA over the synthetic fixture bindings of
trial.portable_fixtures (51 textile treatments, 52 maintenance operations
with work order parents, 53 instrument checks). Each expected typed plan is
written from the wording and the lowering rules, never captured from a run.
"Cross" marks a question the stage path also reads; its synthesized plan must
equal a verified stage reading, which checks the lowering independently.
"""

from __future__ import annotations

TINTED = ["eq", "status", ["state", "T"]]
RINSED = ["eq", "status", ["state", "R"]]
DRIFT = ["eq", "status", ["state", "D"]]
LEAK = ["eq", "status", ["state", "W"]]
COMPLETED = ["eq", "status", ["state", "C"]]
CANCELLED = ["eq", "status", ["state", "K"]]
BASIN = ["eq", "region", ["zone", "Basin"]]
SCOURED = ["eq", "status", ["state", "S"]]
BLEACHED = ["eq", "status", ["state", "B"]]
FIXED = ["eq", "status", ["state", "X"]]
AMBER = ["eq", "area", ["place", "Amber"]]

# Qualitative comparisons and temporal anchors whose sides, direction and
# strictness come from the wording.
MORE = "How many fabric batches had more Scoured treatments than Fixed treatments at Amber?"
AFTER_FIRST = "How many Bleached treatments happened after each fabric batch first had a Fixed treatment?"
HIGHER = (
    "How many fabric batches had higher total dye cost for Scoured treatments than Fixed treatments at Amber?"
)

# (domain, question, program, expected typed plan, cross-checked with the stage path)
ADMITTED = (
    (
        51,
        "How many fabric batches had more Tinted treatments than Rinsed treatments?",
        "group entity; qualify rows(p1)>rows(p2); report groups",
        dict(
            steps=[
                ["group", ["entity"], {"v0": ["count_if", TINTED], "v1": ["count_if", RINSED]}],
                ["filter", ["gt", "v0", "v1"]],
            ],
            result=["distinct", "entity"],
        ),
        True,
    ),
    (
        51,
        (
            "For fabric batches with at least 2 Tinted treatments, "
            "what is the total dye cost of all their treatments?"
        ),
        "group entity; qualify n1(rows(p1)); report sum(cents)",
        dict(
            steps=[
                ["group", ["entity"], {"v0": ["count_if", TINTED], "v1": ["sum", "cents"]}],
                ["filter", ["ge", "v0", 2]],
            ],
            result=["sum", "v1"],
        ),
        True,
    ),
    (
        52,
        "What is the total authorised amount of work orders that had at least one Cancelled operation?",
        "group entity; qualify n1(rows(p1)); report budget",
        dict(
            grain="parent",
            rollup={"v0": ["count_if", CANCELLED]},
            steps=[["filter", ["ge", "v0", 1]]],
            result=["sum", "budget"],
        ),
        True,
    ),
    (
        53,
        "What is the total adjustment of each station's last check, keeping ties?",
        "rank last; report sum(cents)",
        dict(
            steps=[["window", ["entity"], {"v0": ["max", "day"]}], ["filter", ["eq", "day", "v0"]]],
            result=["sum", "cents"],
        ),
        True,
    ),
    (
        52,
        "How many work orders had both a Completed operation and a Cancelled operation?",
        "group entity; qualify any(p1) and any(p2); report groups",
        dict(
            grain="parent",
            rollup={"v0": ["count_if", COMPLETED], "v1": ["count_if", CANCELLED]},
            steps=[["filter", ["and", ["ge", "v0", 1], ["ge", "v1", 1]]]],
            result=["count"],
        ),
        True,
    ),
    (
        51,
        "What is the total dye cost of Tinted treatments minus Rinsed treatments?",
        "report sum(cents,p1)-sum(cents,p2)",
        dict(
            steps=[
                [
                    "group",
                    [],
                    {
                        "v0": ["sum", ["if", TINTED, "cents", 0]],
                        "v1": ["sum", ["if", RINSED, "cents", 0]],
                    },
                ],
                ["derive", {"v2": ["sub", "v0", "v1"]}],
            ],
            result=["sum", "v2"],
        ),
        False,
    ),
    (
        53,
        "What is the largest total adjustment of any weather station that recorded at least 2 Drift checks?",
        "group entity; qualify n1(rows(p1)); report max(sum(cents))",
        dict(
            steps=[
                ["group", ["entity"], {"v0": ["count_if", DRIFT], "v1": ["sum", "cents"]}],
                ["filter", ["ge", "v0", 2]],
                ["group", [], {"v2": ["max", "v1"]}],
            ],
            result=["sum", "v2"],
        ),
        False,
    ),
    (
        53,
        "How many weather stations recorded a Leak check after their first Drift check?",
        "group entity; qualify any(p1 and day>first(p2)); report groups",
        dict(
            steps=[
                ["window", ["entity"], {"v0": ["min", ["if", DRIFT, "day"]]}],
                ["group", ["entity"], {"v1": ["count_if", ["and", LEAK, ["gt", "day", "v0"]]]}],
                ["filter", ["ge", "v1", 1]],
            ],
            result=["distinct", "entity"],
        ),
        False,
    ),
    (
        51,
        "What is the highest number of Tinted treatments recorded on the same day?",
        "group day; report max(rows(p1))",
        dict(
            steps=[
                ["group", ["day"], {"v0": ["count_if", TINTED]}],
                ["group", [], {"v1": ["max", "v0"]}],
            ],
            result=["sum", "v1"],
        ),
        False,
    ),
    (
        53,
        "How many weather stations only ever recorded Drift checks?",
        "group entity; qualify all(p1); report groups",
        dict(
            steps=[
                ["group", ["entity"], {"v0": ["count_if", DRIFT], "v1": ["count"]}],
                ["filter", ["and", ["eq", "v0", "v1"], ["ge", "v1", 1]]],
            ],
            result=["distinct", "entity"],
        ),
        False,
    ),
    (
        52,
        "How many work orders had their charges exceed the authorised amount?",
        "group entity; qualify sum(cents)>budget; report groups",
        dict(
            grain="parent",
            rollup={"v0": ["sum", "cents"]},
            steps=[["filter", ["gt", "v0", "budget"]]],
            result=["count"],
        ),
        False,
    ),
    (
        52,
        "How many work orders in Basin had no Cancelled operation?",
        "group entity; qualify p1 and none(p2); report groups",
        dict(
            grain="parent",
            rollup={"v0": ["count_if", CANCELLED]},
            steps=[["filter", ["and", BASIN, ["eq", "v0", 0]]]],
            result=["count"],
        ),
        False,
    ),
    (
        52,
        "What is the total charge of each work order's first operation, keeping ties?",
        "rank first; report sum(cents)",
        dict(
            grain="detail",
            steps=[["window", ["entity"], {"v0": ["min", "day"]}], ["filter", ["eq", "day", "v0"]]],
            result=["sum", "cents"],
        ),
        False,
    ),
    (
        51,
        MORE,
        "keep p3; group entity; qualify rows(p1)>rows(p2); report groups",
        dict(
            steps=[
                ["filter", AMBER],
                ["group", ["entity"], {"v0": ["count_if", SCOURED], "v1": ["count_if", FIXED]}],
                ["filter", ["gt", "v0", "v1"]],
            ],
            result=["distinct", "entity"],
        ),
        False,
    ),
    (
        51,
        AFTER_FIRST,
        "report rows(p1 and day>first(p2))",
        dict(
            steps=[
                ["window", ["entity"], {"v0": ["min", ["if", FIXED, "day"]]}],
                ["filter", ["and", BLEACHED, ["gt", "day", "v0"]]],
            ],
            result=["count"],
        ),
        False,
    ),
    (
        51,
        HIGHER,
        "keep p3; group entity; qualify sum(cents,p1)>sum(cents,p2); report groups",
        dict(
            steps=[
                ["filter", AMBER],
                [
                    "group",
                    ["entity"],
                    {
                        "v0": ["sum", ["if", SCOURED, "cents", 0]],
                        "v1": ["sum", ["if", FIXED, "cents", 0]],
                    },
                ],
                ["filter", ["gt", "v0", "v1"]],
            ],
            result=["distinct", "entity"],
        ),
        False,
    ),
    (
        52,
        "How many work orders had zero Cancelled operations?",
        "group entity; qualify n1(rows(p1)); report groups",
        dict(
            grain="parent",
            rollup={"v0": ["count_if", CANCELLED]},
            steps=[["filter", ["eq", "v0", 0]]],
            result=["count"],
        ),
        False,
    ),
    (
        53,
        "What is the total adjustment of Drift checks with an adjustment below -100 cents?",
        "report sum(cents,p1 and n1(cents))",
        dict(steps=[["filter", ["and", DRIFT, ["lt", "cents", -100]]]], result=["sum", "cents"]),
        False,
    ),
    (
        53,
        "What is the total adjustment of checks with a negative adjustment?",
        "report sum(cents,n1(cents))",
        dict(steps=[["filter", ["lt", "cents", 0]]], result=["sum", "cents"]),
        False,
    ),
    (
        51,
        "How many fabric batches logging Tinted treatments had at least 2 Rinsed treatments?",
        "group entity; qualify any(p1) and n1(rows(p2)); report groups",
        dict(
            steps=[
                ["group", ["entity"], {"v0": ["count_if", TINTED], "v1": ["count_if", RINSED]}],
                ["filter", ["and", ["ge", "v0", 1], ["ge", "v1", 2]]],
            ],
            result=["distinct", "entity"],
        ),
        False,
    ),
)

PASSED = ["eq", "status", ["state", "V"]]
RIDGE = ["eq", "area", ["place", "Ridge"]]
MARSH = ["eq", "area", ["place", "Marsh"]]
LICHEN = ["eq", "area", ["place", "Lichen"]]

# (domain, question, plan the bounded builder must offer), at least two wordings per capability.
BUILT = (
    # A peak over groups.
    ADMITTED[6][:2] + (ADMITTED[6][3],),
    # A peak over calendar days.
    ADMITTED[8][:2] + (ADMITTED[8][3],),
    (
        53,
        "What is the largest number of Leak checks recorded on any one day?",
        dict(
            steps=[["group", ["day"], {"v0": ["count_if", LEAK]}], ["group", [], {"v1": ["max", "v0"]}]],
            result=["sum", "v1"],
        ),
    ),
    # Temporal order relative to each entity's first anchored row.
    ADMITTED[7][:2] + (ADMITTED[7][3],),
    ADMITTED[14][:2] + (ADMITTED[14][3],),
    # Comparing two qualified histories, by "than" and by a verb.
    ADMITTED[13][:2] + (ADMITTED[13][3],),
    ADMITTED[15][:2] + (ADMITTED[15][3],),
    (
        51,
        "How many fabric batches had Tinted treatments that outnumbered their Rinsed treatments?",
        ADMITTED[0][3],
    ),
    # A zero count of events.
    ADMITTED[16][:2] + (ADMITTED[16][3],),
    (
        51,
        "How many fabric batches had 0 Rinsed treatments?",
        dict(
            steps=[["group", ["entity"], {"v0": ["count_if", RINSED]}], ["filter", ["eq", "v0", 0]]],
            result=["distinct", "entity"],
        ),
    ),
    # A signed threshold: a boundary below zero, and a magnitude with a direction.
    ADMITTED[17][:2] + (ADMITTED[17][3],),
    (
        53,
        "What is the total adjustment of checks with a negative adjustment of more than 100 cents?",
        dict(steps=[["filter", ["lt", "cents", -100]]], result=["sum", "cents"]),
    ),
    # Row-local conditions, one of them defined by the question itself.
    (
        51,
        "A costly treatment means one that cost more than 5000 cents. "
        "How many costly Tinted treatments were recorded at Lichen?",
        dict(steps=[["filter", ["and", ["gt", "cents", 5000], TINTED, LICHEN]]], result=["count"]),
    ),
    (
        51,
        "A heavy treatment is defined as one with more than 20 fabric metres. "
        "What is the total dye cost of heavy Rinsed treatments?",
        dict(steps=[["filter", ["and", ["gt", "units", 20], RINSED]]], result=["sum", "cents"]),
    ),
)

# More than the builder may place: one written program over numbered meanings.
WRITTEN = (
    53,
    "What is the largest total adjustment of any weather station that recorded at least 2 Drift checks "
    "and a Leak check at Ridge and a Passed check at Marsh?",
    "group entity; qualify n1(rows(p1)) and any(p2 and p3) and any(p4 and p5); report max(sum(cents))",
    dict(
        steps=[
            [
                "group",
                ["entity"],
                {
                    "v0": ["count_if", DRIFT],
                    "v1": ["count_if", ["and", LEAK, RIDGE]],
                    "v2": ["count_if", ["and", PASSED, MARSH]],
                    "v3": ["sum", "cents"],
                },
            ],
            ["filter", ["and", ["ge", "v0", 2], ["ge", "v1", 1], ["ge", "v2", 1]]],
            ["group", [], {"v4": ["max", "v3"]}],
        ],
        result=["sum", "v4"],
    ),
)

# (domain, question, the only names an abstaining request may offer)
ABSTAINED = (
    # An unread qualifier of the counted population may be a missing fact.
    (52, "How many urgent work orders had a Cancelled operation?", ["urgent"]),
    (51, "How many organic fabric batches had a Tinted treatment?", ["organic"]),
    # An unsupported operation is not a missing fact.
    (51, "What is the average dye cost of Tinted treatments?", []),
)

# Wording that must never ground: a range of a signed magnitude, an unread definition.
UNGROUNDED = (
    (53, "What is the total adjustment of checks with a negative adjustment of less than 100 cents?"),
    (51, "A costly treatment means one that was urgent. How many costly Tinted treatments were there?"),
    (
        51,
        "A costly treatment means one that cost more than 5000 cents. How many Tinted treatments were there?",
    ),
)

# Equivalent forms that must also be admitted.
EQUIVALENT = (
    # The mirrored comparison is the same test.
    (51, MORE, "keep p3; group entity; qualify rows(p2)<rows(p1); report groups"),
    # A value after B's noun phrase may restrict both sides.
    (51, MORE, "group entity; qualify rows(p1 and p3)>rows(p2 and p3); report groups"),
    (51, HIGHER, "keep p3; group entity; qualify sum(cents,p2)<sum(cents,p1); report groups"),
)

# (domain, question, program, the named check that must reject it)
REJECTED = (
    # The question counts batches, the program counts treatments.
    (51, ADMITTED[0][1], "group entity; qualify rows(p1)>rows(p2); report rows", "unit"),
    # A named value is dropped.
    (51, ADMITTED[0][1], "group entity; qualify any(p1); report groups", "meanings"),
    # No literal number exists in the language.
    (51, ADMITTED[0][1], "group entity; qualify rows(p1)>2; report groups", "syntax"),
    # "at least 2 Tinted treatments" counts rows, never a sum of cents.
    (51, ADMITTED[1][1], "group entity; qualify n1(sum(cents,p1)); report sum(cents)", "meanings"),
    # A number is used twice.
    (51, ADMITTED[1][1], "group entity; qualify n1(rows(p1)) and n1(rows); report sum(cents)", "meanings"),
    # "largest" is a peak over groups, not a total.
    (53, ADMITTED[6][1], "group entity; qualify n1(rows(p1)); report sum(cents)", "wording"),
    # "only" is a universal test, not an existence test.
    (53, ADMITTED[9][1], "group entity; qualify any(p1); report groups", "wording"),
    # "each station's last" ranks within each station, never over all rows.
    (53, ADMITTED[3][1], "rank last overall; report sum(cents)", "wording"),
    # "minus" must subtract.
    (51, ADMITTED[5][1], "report sum(cents,p1 or p2)", "wording"),
    # A per-batch list is not one number: a grouping must be consumed.
    (51, "For each fabric batch, what is the total dye cost?", "group entity; report sum(cents)", "wording"),
    (51, "For each fabric batch, what is the total dye cost?", "report sum(cents)", "wording"),
    # "work orders ... had no Cancelled operation" may not become a row filter.
    (52, ADMITTED[11][1], "keep p1 and not p2; group entity; report groups", "obligation"),
    # SQL or prose is never a program.
    (51, ADMITTED[0][1], "select count(*) from treatments", "syntax"),
    # "more A than B": the direction, strictness and sides come from the wording.
    (51, MORE, "keep p3; group entity; qualify rows(p1)<rows(p2); report groups", "wording"),
    (51, MORE, "keep p3; group entity; qualify rows(p2)>rows(p1); report groups", "wording"),
    (51, MORE, "keep p3; group entity; qualify rows(p1)>=rows(p2); report groups", "wording"),
    (51, MORE, "keep p3; group entity; qualify rows(p2)<=rows(p1); report groups", "wording"),
    # A trailing value may not restrict one side only: that reading is ambiguous.
    (51, MORE, "group entity; qualify rows(p1)>rows(p2 and p3); report groups", "wording"),
    # "after" is strict and its anchor is the phrase after it.
    (51, AFTER_FIRST, "report rows(p1 and day>=first(p2))", "wording"),
    (51, AFTER_FIRST, "report rows(p2 and day>first(p1))", "wording"),
    (51, AFTER_FIRST, "report rows(p1 and day<first(p2))", "wording"),
    (51, AFTER_FIRST, "report rows(p1 and day>last(p2))", "wording"),
    (51, AFTER_FIRST, "report rows(p1 and p2 and day>first(p2))", "wording"),
    # Both sides of "higher total dye cost" are cents.
    (51, HIGHER, "keep p3; group entity; qualify sum(cents,p1)>rows(p2); report groups", "wording"),
    (51, HIGHER, "keep p3; group entity; qualify rows(p1)>rows(p2); report groups", "wording"),
    (51, HIGHER, "keep p3; group entity; qualify sum(units,p1)>sum(units,p2); report groups", "wording"),
    # A parent amount is compared with cents only.
    (52, ADMITTED[10][1], "group entity; qualify rows>budget; report groups", "wording"),
    (52, ADMITTED[10][1], "group entity; qualify sum(cents)<budget; report groups", "wording"),
)

MADDER = ["eq", "area", ["place", "Madder"]]
# A number in the anchor phrase bounds the anchor; before the cue it bounds the counted rows.
ANCHOR_COST = (
    "How many Rinsed treatments happened after each fabric batch first had a Tinted treatment "
    "costing more than 5200 cents?"
)
COUNTED_COST = (
    "How many Rinsed treatments costing more than 5200 cents happened after each fabric batch "
    "first had a Tinted treatment?"
)
# Exact single counts, and each object counted once.
SINGLE = "How many fabric batches had just a single Bleached treatment?"
ONLY_ONE = "How many fabric batches had only one Bleached treatment?"
ONCE = "How many fabric batches had a Bleached treatment, counting each batch once?"
# Two operand-local places.
PLACED = "How many fabric batches had more Bleached treatments at Amber than Fixed treatments at Madder?"
ONE_PER_BATCH = dict(
    steps=[["group", ["entity"], {"v0": ["count_if", BLEACHED]}], ["filter", ["eq", "v0", 1]]],
    result=["distinct", "entity"],
)
PER_ROW_TINTED = dict(steps=[["filter", ["and", TINTED, ["gt", "cents", 100]]]], result=["sum", "cents"])
BELOW_100 = dict(steps=[["filter", ["lt", "cents", -100]]], result=["sum", "cents"])
REDO_AT_LICHEN = dict(steps=[["filter", ["and", RINSED, ["gt", "cents", 100], LICHEN]]], result=["count"])
EACH_COST = "How many fabric batches had Tinted treatments that each cost more than 100 cents?"

ADMITTED += (
    (
        51,
        ANCHOR_COST,
        "report rows(p1 and day>first(p2 and n1(cents)))",
        dict(
            steps=[
                [
                    "window",
                    ["entity"],
                    {"v0": ["min", ["if", ["and", TINTED, ["gt", "cents", 5200]], "day"]]},
                ],
                ["filter", ["and", RINSED, ["gt", "day", "v0"]]],
            ],
            result=["count"],
        ),
        False,
    ),
    (
        51,
        COUNTED_COST,
        "report rows(p1 and n1(cents) and day>first(p2))",
        dict(
            steps=[
                ["window", ["entity"], {"v0": ["min", ["if", TINTED, "day"]]}],
                ["filter", ["and", RINSED, ["gt", "cents", 5200], ["gt", "day", "v0"]]],
            ],
            result=["count"],
        ),
        False,
    ),
    (51, SINGLE, "group entity; qualify n1(rows(p1)); report groups", ONE_PER_BATCH, False),
    (51, ONLY_ONE, "group entity; qualify n1(rows(p1)); report groups", ONE_PER_BATCH, False),
    (
        51,
        ONCE,
        "group entity; qualify any(p1); report groups",
        dict(
            steps=[["group", ["entity"], {"v0": ["count_if", BLEACHED]}], ["filter", ["ge", "v0", 1]]],
            result=["distinct", "entity"],
        ),
        False,
    ),
    (
        51,
        PLACED,
        "group entity; qualify rows(p1 and p2)>rows(p3 and p4); report groups",
        dict(
            steps=[
                [
                    "group",
                    ["entity"],
                    {
                        "v0": ["count_if", ["and", BLEACHED, AMBER]],
                        "v1": ["count_if", ["and", FIXED, MADDER]],
                    },
                ],
                ["filter", ["gt", "v0", "v1"]],
            ],
            result=["distinct", "entity"],
        ),
        False,
    ),
    # A zero count across a neutral participle.
    (
        52,
        "How many work orders had zero recorded Cancelled operations?",
        "group entity; qualify n1(rows(p1)); report groups",
        ADMITTED[16][3],
        False,
    ),
    (
        51,
        "How many fabric batches had 0 logged Rinsed treatments?",
        "group entity; qualify n1(rows(p1)); report groups",
        dict(
            steps=[["group", ["entity"], {"v0": ["count_if", RINSED]}], ["filter", ["eq", "v0", 0]]],
            result=["distinct", "entity"],
        ),
        False,
    ),
    # An amount of every single row.
    (
        51,
        "What is the total dye cost of Tinted treatments costing more than 100 cents each?",
        "report sum(cents,p1 and n1(cents))",
        PER_ROW_TINTED,
        False,
    ),
    (
        51,
        EACH_COST,
        "group entity; qualify any(p1 and n1(cents)); report groups",
        dict(
            steps=[
                ["group", ["entity"], {"v0": ["count_if", ["and", TINTED, ["gt", "cents", 100]]]}],
                ["filter", ["ge", "v0", 1]],
            ],
            result=["distinct", "entity"],
        ),
        False,
    ),
    # A negative amount compared by its magnitude.
    (
        53,
        "What is the total adjustment of checks that were more negative than -100 cents?",
        "report sum(cents,n1(cents))",
        BELOW_100,
        False,
    ),
    (
        53,
        "What is the total adjustment of checks with a negative adjustment exceeding 100 cents in magnitude?",
        "report sum(cents,n1(cents))",
        BELOW_100,
        False,
    ),
    # A released action named by a definition.
    (
        51,
        "A redo is a Rinsed treatment that cost more than 100 cents. "
        "How many redo treatments were recorded at Lichen?",
        "report rows(p1 and p2)",
        REDO_AT_LICHEN,
        False,
    ),
    (
        51,
        "Rinsed treatments costing more than 100 cents are called redos. How many redos happened at Lichen?",
        "report rows(p1 and p2)",
        REDO_AT_LICHEN,
        False,
    ),
)

REJECTED += (
    # The anchor phrase's number may not bound the counted rows, nor the reverse.
    (51, ANCHOR_COST, "report rows(p1 and n1(cents) and day>first(p2))", "wording"),
    (51, COUNTED_COST, "report rows(p1 and day>first(p2 and n1(cents)))", "wording"),
    # An exact single count is never an existence test.
    (51, SINGLE, "group entity; qualify any(p1); report groups", "meanings"),
    # Counting each batch once fixes the reported unit.
    (51, "How many Bleached treatments were recorded, counting each batch once?", "report rows(p1)", "unit"),
    # Operand-local places stay with their operands.
    (51, PLACED, "keep p4; group entity; qualify rows(p1 and p2)>rows(p3); report groups", "wording"),
    (51, PLACED, "group entity; qualify rows(p1 and p2 and p4)>rows(p3 and p4); report groups", "wording"),
    (51, PLACED, "keep p2; group entity; qualify rows(p1)>rows(p3 and p4); report groups", "wording"),
    # An amount of every single row is never a group total.
    (51, EACH_COST, "group entity; qualify n1(sum(cents,p1)); report groups", "meanings"),
)

# Ambiguous quantities and two-sided signed ranges are never read.
AMBIGUOUS = (
    (51, "How many fabric batches had a single Bleached treatment?"),
    (51, "How many fabric batches had a Bleached treatment only once?"),
    (53, "What is the total adjustment of checks that were less negative than -100 cents?"),
)

# Every new case the builder must offer itself, except one whose bound and value are two tests.
BUILT += tuple((x[0], x[1], x[3]) for x in ADMITTED[20:] if x[1] != EACH_COST)
