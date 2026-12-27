"""What can be shown about every compiled statement in the Trino dialect without a Trino server.

The compiler writes one statement, in the Trino dialect. The trial runs it in SQLite after a
mechanical adaptation (`span_staged_eval._adapt`): the catalog and schema of a table are dropped,
DATE_DIFF becomes a difference of Julian days, DAY_OF_WEEK a formula on SQLite's weekday, and a
written day loses its cast. Nothing here runs a statement on Trino. Each test states a property
of the text of the statements under which the two engines cannot differ in one known way:

    division            a division of two whole numbers truncates in both engines, so the
                        dividend is always a DOUBLE and the divisor a written number or
                        NULLIF(x, 0)
    a cast to BIGINT    Trino rounds a DOUBLE and SQLite truncates it, so only a whole value is
                        cast: after FLOOR, CEIL or ROUND, or the digits of a day
    the order of nulls  every ORDER BY says NULLS LAST
    whole numbers       a written number is a 32-bit INTEGER in Trino when it fits, so no
                        arithmetic of two written numbers is left in a statement
    the remainder       its sign differs between engines for negative values; none is written
    a cut of rows       no LIMIT: a pick is a numbered row under an order that decides
"""

from __future__ import annotations

import pytest
import sqlglot
from sqlglot import exp

from tests.test_span_draft_admission import statements
from tests.test_span_draft_plan import TEXTILE, TREATMENTS
from trial.span_draft_catalog import catalog
from trial.span_draft_plan import compile_plan
from trial.span_staged_eval import execute

FUNCTIONS = {
    "Abs",
    "And",
    "Avg",
    "Case",
    "Cast",
    "Ceil",
    "Coalesce",
    "Count",
    "DateAdd",
    "DateDiff",
    "DayOfWeekIso",
    "DenseRank",
    "Exists",
    "FirstValue",
    "Floor",
    "Greatest",
    "If",
    "Lag",
    "LastValue",
    "Lead",
    "Least",
    "Max",
    "Min",
    "Nullif",
    "Or",
    "Rank",
    "Round",
    "RowNumber",
    "Substring",
    "Sum",
}
WHOLE = (exp.Floor, exp.Ceil, exp.Round, exp.Substring)


def trees() -> list[exp.Expr]:
    return [sqlglot.parse_one(compiled.sql, read="trino") for _, _, _, compiled in statements()]


def _double(node: exp.Expr) -> bool:
    return any(
        isinstance(n, exp.Cast) and n.to.this == exp.DataType.Type.DOUBLE
        for n in node.walk(prune=lambda n: isinstance(n, exp.Select))
    )


def _whole(node: exp.Expr) -> bool:
    """Whether a value is whole by its form: a rounded value, the digits of a day, or sums,
    differences and the larger or smaller of such values."""
    node = node.unnest()
    if isinstance(node, WHOLE):
        return True
    if isinstance(node, exp.Case):
        branches = [branch.args["true"] for branch in node.args["ifs"]]
        return all(_whole(value) for value in (*branches, node.args["default"]))
    if isinstance(node, (exp.Add, exp.Sub, exp.Greatest, exp.Least)):
        parts = (
            [node.this, node.expression] if isinstance(node, exp.Binary) else [node.this, *node.expressions]
        )
        return all(
            _whole(part) or (isinstance(part.unnest(), exp.Literal) and part.unnest().is_int)
            for part in parts
        )
    return False


def test_every_statement_is_one_trino_statement_of_known_functions() -> None:
    assert len(trees()) == len(statements()) > 600
    for tree in trees():
        assert sqlglot.parse_one(tree.sql(dialect="trino"), read="trino") == tree
        assert not list(tree.find_all(exp.Anonymous))
        assert {type(node).__name__ for node in tree.find_all(exp.Func)} <= FUNCTIONS


def test_no_division_is_between_whole_numbers_and_no_divisor_can_be_zero() -> None:
    seen = 0
    for tree in trees():
        assert not list(tree.find_all(exp.IntDiv, exp.Mod))
        for div in tree.find_all(exp.Div):
            seen += 1
            assert _double(div.this), div.sql(dialect="trino")
            by = div.expression.unnest()
            if isinstance(by, exp.Literal):
                assert by.is_number and float(by.this) != 0
            else:
                assert isinstance(by, exp.Nullif) and by.expression.sql() == "0", div.sql(dialect="trino")
    assert seen > 0


def test_only_a_whole_value_is_cast_to_a_whole_number() -> None:
    seen = 0
    for tree in trees():
        for cast in tree.find_all(exp.Cast):
            if cast.to.this == exp.DataType.Type.BIGINT:
                seen += 1
                assert _whole(cast.this), cast.sql(dialect="trino")
            else:
                assert cast.to.this in (
                    exp.DataType.Type.DOUBLE,
                    exp.DataType.Type.DATE,
                    exp.DataType.Type.VARCHAR,
                ), cast.sql(dialect="trino")
    assert seen > 0


def test_every_order_says_where_the_nulls_go_and_no_statement_cuts_rows() -> None:
    seen = 0
    for (_, _, _, compiled), tree in zip(statements(), trees(), strict=True):
        assert not list(tree.find_all(exp.Limit, exp.Offset, exp.Fetch))
        ordered = list(tree.find_all(exp.Ordered))
        seen += len(ordered)
        assert all(item.args.get("nulls_first") is False for item in ordered)
        # The dialect leaves its default unwritten when it writes a statement again, so the
        # words are counted in the statement as the compiler wrote it.
        assert compiled.sql.count(" NULLS LAST") == len(ordered)
    assert seen > 0


def test_no_arithmetic_of_two_written_numbers_is_left_but_a_negated_one() -> None:
    for tree in trees():
        for node in tree.find_all(exp.Add, exp.Sub, exp.Mul):
            left, right = node.this.unnest(), node.expression.unnest()
            if isinstance(left, exp.Literal) and isinstance(right, exp.Literal):
                # A negative number of days is written as 0 minus the number.
                assert isinstance(node, exp.Sub) and left.this == "0" and abs(int(right.this)) < 2**31
        for literal in tree.find_all(exp.Literal):
            if literal.is_int:
                assert abs(int(literal.this)) < 2**63


def test_a_value_from_other_rows_is_one_aggregate_matched_by_equality() -> None:
    """The form of every subquery that reads the row around it: one aggregate without GROUP BY,
    or a test for a row, matched with the row around it by equalities only."""
    seen = 0
    for tree in trees():
        for sub in tree.find_all(exp.Subquery, exp.Exists):
            inner = sub.this
            if not isinstance(inner, exp.Select) or inner.args.get("where") is None:
                continue
            if isinstance(sub, exp.Subquery) and isinstance(sub.parent, (exp.From, exp.Join)):
                continue
            own = {source.alias_or_name for source in inner.find_all(exp.Table, exp.Subquery)}
            outer = [c for c in inner.args["where"].find_all(exp.Column) if c.table and c.table not in own]
            if not outer:
                continue
            seen += 1
            assert inner.args.get("group") is None and not inner.args.get("joins")
            for column in outer:
                assert isinstance(column.parent, exp.EQ), inner.sql(dialect="trino")
            if isinstance(sub, exp.Subquery):
                assert len(inner.selects) == 1 and list(inner.selects[0].find_all(exp.AggFunc))
    assert seen > 0


@pytest.mark.parametrize(
    ("mode", "figure"),
    # The net cost of batch 1 at Amber is 3750 cents; taken negative and divided by 100 it is
    # -37.5, the value on which the four ways of rounding differ.
    [("floor", -38), ("ceil", -37), ("trunc", -37), ("nearest", -38)],
)
def test_each_way_of_rounding_casts_a_whole_value(mode: str, figure: int) -> None:
    amber = ["from", "rows", ["sum", "dye_cost_cents", ["eq", "dye_house", "Amber"]]]
    plan = {"steps": [], "answer": ["div", ["sub", 0, amber], 100, mode], "empty": 0}
    compiled = compile_plan(plan, catalog(TEXTILE))
    tree = sqlglot.parse_one(compiled.sql, read="trino")
    casts = [c for c in tree.find_all(exp.Cast) if c.to.this == exp.DataType.Type.BIGINT]
    assert casts and all(_whole(cast.this) for cast in casts)
    assert execute(compiled.sql, TEXTILE, TREATMENTS, None) == figure
