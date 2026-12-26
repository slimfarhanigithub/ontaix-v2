"""An overflow repair needs an integer proof on both sides and an unchanged scope."""

import pytest
import sqlglot
from sqlglot import exp

from ontaix_engine.analytics.integer_products import widen_products
from trial.holdout_policy import screen
from trial.holdout_requests import binding


def query(test="part * 4 < whole * 3", value="adjustment_cents", where=True):
    comparison = f" WHERE {test}" if where else ""
    measure = "pieces" if where else f"CASE WHEN {test} THEN pieces ELSE 0 END"
    return f"""SELECT COALESCE(SUM({measure}), 0)
FROM (
 SELECT pieces, running - amount AS part, whole
 FROM (
  SELECT pieces, {value} AS amount,
     SUM({value}) OVER (PARTITION BY hub ORDER BY event_id
         ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW) AS running,
     SUM(adjustment_cents) OVER (PARTITION BY hub) AS whole
  FROM memory.ops.parcel_events
 )
){comparison}"""


@pytest.mark.parametrize("where", [True, False])
@pytest.mark.parametrize("op", ["=", "<>", "<", ">", "<=", ">="])
@pytest.mark.parametrize("reverse", [True, False])
def test_widen_only_the_literal_tokens(where, op, reverse):
    left, right = ("4 * part", "3 * whole") if reverse else ("part * 4", "whole * 3")
    original = query(f"{left} {op} {right}", where=where)
    assert screen(original, 34) is None
    changed = widen_products(original, binding(34))
    assert changed == original.replace("4", "CAST(4 AS DECIMAL(19,0))").replace(
        "3", "CAST(3 AS DECIMAL(19,0))"
    )
    assert screen(changed, 34) is None
    assert widen_products(changed, binding(34)) == changed
    assert len(list(sqlglot.parse_one(changed, read="trino").find_all(exp.Cast))) == 2


@pytest.mark.parametrize(
    "test",
    [
        "part * 4.0 < whole * 3",
        "part * 4 < whole * 3e0",
        "part * 4 < whole * 0",
        "part * 4 < whole * -3",
        "part * 4 < whole * 9223372036854775808",
        "part * 4 < whole * 3 / 2",
        "part * 4 < whole",
        "part * 4 < 3 * CAST(whole AS DOUBLE)",
        "TRY(part * 4 < whole * 3)",
        "part * 4 /* explanation */ < whole * 3",
        "part * 4 < whole * 3 OR whole * 4 > part * 3",
        "part * 4 < whole * 3 AND other = 1",
    ],
)
def test_unsupported_comparisons_are_unchanged(test):
    sql = query(test)
    assert widen_products(sql, binding(34)) == sql


@pytest.mark.parametrize(
    "value",
    [
        "CAST(adjustment_cents AS DOUBLE)",
        "adjustment_cents / 3.0",
        "COALESCE(adjustment_cents, 0.0)",
        "CAST(adjustment_cents AS DECIMAL(38, 2))",
        "CASE WHEN pieces > 0 THEN adjustment_cents ELSE 1.5 END",
    ],
)
def test_follow_fields_to_their_sources(value):
    sql = query(value=value)
    assert widen_products(sql, binding(34)) == sql


@pytest.mark.parametrize(
    "sql",
    [
        query().replace("SUM(adjustment_cents)", "AVG(adjustment_cents)"),
        query().replace("running - amount AS part", "running - amount AS part, 1.25 AS part"),
        query().replace("running - amount AS part", "running - amount AS part, 1.25 AS PART"),
        query().replace(") WHERE", ") AS q(a, b, c) WHERE"),
        query().replace("parcel_events", "unreleased"),
        query().replace("parcel_events", "parcel_events WHERE hub = 'not a hub'"),
        query().replace("SUM(pieces)", "SUM(pieces) OVER ()"),
        "DELETE FROM memory.ops.parcel_events WHERE pieces * 4 = event_id * 3",
        "SELECT 'invalid",
    ],
)
def test_no_change_to_ambiguous_invalid_or_out_of_scope_proposals(sql):
    assert widen_products(sql, binding(34)) == sql


@pytest.mark.parametrize(
    "expr",
    [
        "NVL(adjustment_cents,0)",
        "\u017fum(adjustment_cents) OVER ()",
        "coale\u017fce(adjustment_cents,0)",
        "IFNULL(adjustment_cents,0)",
        '"coalesce"(adjustment_cents,0)',
        "COALESCE(adjustment_cents,,0)",
        "COALESCE(,adjustment_cents,0)",
        "SUM(adjustment_cents,) OVER ()",
        "1.25",
    ],
)
def test_unproven_original_function_or_alias(expr):
    sql = f"""SELECT SUM(pieces)
    FROM (SELECT pieces, {expr} AS adjustment_cents FROM memory.ops.parcel_events) x
    WHERE adjustment_cents * 4 < 3 * pieces"""
    assert widen_products(sql, binding(34)) == sql


@pytest.mark.parametrize("mode", ["accept", "deny", "metadata"])
def test_product_reports_are_drafts_only(mode):
    from ontaix_engine.analytics.integer_products import draft_product_report
    from ontaix_engine.engine import EngineUnavailableError
    from ontaix_engine.models.draft import DraftedQuery, DraftRefused
    from trial.holdout_requests import Scoped

    calls = []
    plans = []

    class Model:
        def complete_json(self, system, user):
            calls.append(user)
            return dict(answerable=True, sql=query(), missing=[])

    class Gate(Scoped):
        def tables(self, refs):
            tables = super().tables(refs)
            if mode == "metadata":
                tables[0] = tables[0].model_copy(update={"columns": tables[0].columns[:-1]})
            return tables

        def plan(self, sql):
            plans.append(sql)
            return "Rejected" if mode == "deny" else None

    r = binding(34)

    def draft():
        return draft_product_report("How many pieces qualified?", r, Model(), Gate(34))

    if mode == "metadata":
        with pytest.raises(EngineUnavailableError):
            draft()
        assert not calls and not plans
        return
    result = draft()
    assert len(calls) == result.attempts == 1 and plans == [widen_products(query(), r)]
    if mode == "deny":
        assert isinstance(result, DraftRefused) and result.failed
    else:
        assert isinstance(result, DraftedQuery) and not result.executed_by_engine and result.sql == plans[0]
