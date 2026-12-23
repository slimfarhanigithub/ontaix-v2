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
