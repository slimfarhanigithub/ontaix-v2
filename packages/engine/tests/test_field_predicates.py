"""Only complete, typed row predicates may reach the trial compiler."""

import pytest
import sqlglot
from sqlglot import exp

from ontaix_engine.analytics.related import RelatedRelease
from trial.field_predicates import condition, parse_scalar, predicate
from trial.portable_fixtures import binding
from trial.relation_program import compile_bound


def test_scoped_state_and_place_lists_bind_original_values():
    release = binding(51)
    steps = predicate("status IN ('S','X') AND area NOT IN ('Flax','Amber')", release)
    assert steps == [
        [
            "filter",
            [
                "and",
                ["or", ["eq", "status", ["state", "S"]], ["eq", "status", ["state", "X"]]],
                ["not", ["or", ["eq", "area", ["place", "Flax"]], ["eq", "area", ["place", "Amber"]]]],
            ],
        ]
    ]
    prepared = compile_bound({"steps": steps, "result": ["count"]}, release)
    assert not isinstance(release, RelatedRelease)
    assert prepared.parameters == (*release.permitted_areas, "S", "X", "Flax", "Amber")


def test_preserve_boolean_precedence_and_null_tests():
    release = binding(51)
    assert predicate("", release) == []
    assert predicate("FLAG OR NOT (units <= -7 OR note IS NOT NULL) AND cents <> +45", release) == [
        [
            "filter",
            [
                "or",
                "flag",
                [
                    "and",
                    ["not", ["or", ["le", "units", -7], ["not", ["null", "note"]]]],
                    ["ne", "cents", 45],
                ],
            ],
        ]
    ]


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("flag", "flag"),
        ("NOT flag", ["not", "flag"]),
        ("flag = false", ["eq", "flag", False]),
        ("flag IS TRUE", ["eq", "flag", True]),
        ("flag != true", ["ne", "flag", True]),
        ("area IN ('Lichen')", ["eq", "area", ["place", "Lichen"]]),
        ("status != 'R'", ["ne", "status", ["state", "R"]]),
        ("cents = -9223372036854775807", ["eq", "cents", -(2**63 - 1)]),
    ],
)
def test_condition_can_be_embedded_in_an_aggregate(text, expected):
    tree = parse_scalar(f"SUM(IF({text}, cents, 0))")
    assert type(tree) is exp.Sum and type(tree.this) is exp.If
    assert condition(tree.this.this, binding(51)) == expected


def test_only_the_budget_comparison_moves_before_the_join():
    r = binding(52)
    steps = predicate("day >= opened AND (budget < -23 AND region = 'Iron Valley') AND flag", r)
    assert steps == [
        ["filter", ["lt", "budget", -23]],
        ["filter", ["and", ["ge", "day", "opened"], ["eq", "region", ["zone", "Iron Valley"]], "flag"]],
    ]
    prepared = compile_bound({"grain": "detail", "steps": steps, "result": ["sum", "units"]}, r)
    assert isinstance(r, RelatedRelease)
    assert prepared.parameters == (*r.permitted_zones, -23, *r.detail.permitted_areas, "Iron Valley")
    assert "_budget" not in prepared.sql and "-23" not in prepared.sql
    assert predicate("budget > 0", r) == [["filter", ["gt", "budget", 0]]]
    with pytest.raises(ValueError):
        condition(parse_scalar("budget > 0"), r)


@pytest.mark.parametrize("text", ["day = opened", "opened = day"])
def test_same_day_is_a_date_test_and_never_a_second_join_key(text):
    release = binding(52)
    steps = predicate(text, release)
    prepared = compile_bound({"grain": "detail", "steps": steps, "result": ["count"]}, release)
    assert steps == [["filter", ["eq", ["days", "opened", "day"], 0]]]
    assert "DATE_DIFF('day', _opened, _day)" in prepared.sql and prepared.parameters[-1] == 0


def test_literals_do_not_cross_release_or_scope():
    first = binding(51).model_copy(update={"permitted_areas": ("Amber",)})
    second = binding(52)
    assert predicate("region IN ('Heath', 'Basin')", second) == [
        ["filter", ["or", ["eq", "region", ["zone", "Heath"]], ["eq", "region", ["zone", "Basin"]]]]
    ]
    for text in ("area = 'Flax'", "region = 'Heath'", "day = opened", "budget = 1", "status = 'C'"):
        with pytest.raises(ValueError):
            predicate(text, first)
    for text in ("status = 'S'", "area = 'Heath'", "region = 'Spindle'", "area IN ('Pulley','PistonX')"):
        with pytest.raises(ValueError):
            predicate(text, second)


@pytest.mark.parametrize(
    "text",
    [
        "operation_day >= opened",
        "entity = 3",
        "workshop = 'Pulley'",
        "x.flag",
        '"flag"',
        "day = day",
        "opened < 1",
        "units = cents",
        "flag = 1",
        "flag > TRUE",
        "flag = 'true'",
        "status = 'Started'",
        "status = 'a'",
        "status IN ('A',NULL)",
        "status < 'A'",
        "status IN 'A'",
        "status IN ()",
        "status IN ('A',)",
        "area IN (,'Spindle')",
        "note = ''",
        "note IS TRUE",
        "flag IS NULL",
        "note LIKE '%test%'",
        "TRUE",
        "1 = 1",
        "units IN (1,2)",
        "units > 1.0",
        "units < '1'",
        "cents = 1e1",
        "units = - -1",
        "units < ++1",
        "units > - +1",
        "units > +-3",
        "+flag",
        "status IN (+'A')",
        "units > 9223372036854775808",
        "units = -9223372036854775808",
        "units = 1 + 1",
        "NOT budget > 5",
        "budget > 5 OR flag",
        "budget > 3 AND budget < 9",
        "budget = cents",
        "flag AND (budget > 2 OR units > 5)",
        "flag AND units > 0 AND unknown = 'x'",
        "flag AND EXISTS (SELECT 1)",
        "flag OR 1 = 1",
        "IF(flag, true, false)",
        "status IN ('A', 'Q', 'P', 'C', 'K', 'A', 'Q', 'P', 'C')",
        "NOT " * 30 + "flag",
    ],
)
def test_never_keep_a_partial_or_untyped_condition(text):
    with pytest.raises(ValueError):
        predicate(text, binding(52))


@pytest.mark.parametrize(
    "text",
    [
        "",
        " ",
        None,
        1,
        "flag OR",
        "flag AS",
        "flag alias",
        "flag AS x",
        "(flag AS)",
        "flag, units",
        "flag;",
        "flag; SELECT 1",
        "flag -- extra",
        "flag /* extra */",
        "/* x */ flag",
        "flag\x00",
        "status = 'X",
        "SELECT 1",
        "(SELECT 1)",
        "DROP TABLE events",
        "VALUES (1)",
        "sum((SELECT cents))",
        "count(*) FROM events",
        "count(*) WHERE flag",
        "sum(cents,)",
        "COUNT(DISTINCT , units)",
        "COUNT(ALL , area)",
        "COUNT(*) FILTER(status='C')",
        "flag AND (SELECT 1)",
        "status IN (SELECT status FROM events)",
        "flag" * 2048,
        "(" * 300 + "flag" + ")" * 300,
        "flag OR " * 300 + "flag",
    ],
)
def test_scalar_consumes_exactly_one_bounded_expression(text):
    with pytest.raises(ValueError):
        parse_scalar(text)


def test_condition_rejects_malformed_or_decorated_trees():
    release = binding(52)
    for tree in (
        sqlglot.parse_one("flag /* comment */", read="trino"),
        exp.And(this=exp.column("flag")),
        exp.EQ(this=exp.column("units"), expression=1),
        exp.column("flag", table="other"),
        exp.In(this=exp.column("status"), expressions=[exp.Literal.string("A")], field=exp.column("x")),
    ):
        with pytest.raises(ValueError):
            condition(tree, release)
