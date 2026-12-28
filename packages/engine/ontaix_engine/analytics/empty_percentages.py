"""Exact whole percentages when the SQL explicitly assigns zero to an empty input."""

from __future__ import annotations

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from ontaix_engine.analytics.precise_draft import _literal, _ratio, _rounded, _safe, _span
from ontaix_engine.analytics.scoped_draft import Release


def _zero_default(node: exp.Expr) -> exp.Expr | None:
    if (
        isinstance(node, exp.Coalesce)
        and not node.args.get("is_nvl")
        and not node.args.get("is_null")
        and len(node.expressions) == 1
        and _literal(node.expressions[0], "0")
    ):
        return node.this.unnest()
    return None


def _without_default(target: exp.Expr) -> exp.Expr | None:
    # Move only a literal zero across rounding or positive scaling. In
    # either case an empty input has result zero. Keep any outer cast.
    if isinstance(target, exp.Floor) and any(target.args.get(k) is not None for k in ("decimals", "to")):
        return None
    inner = _rounded(target)
    if inner is None:
        return None
    measure = _zero_default(inner)
    if measure is not None:
        return measure.copy()
    if isinstance(inner, exp.Mul):
        for side in ("this", "expression"):
            avg = _zero_default(inner.args[side].unnest())
            if isinstance(avg, exp.Avg):
                result = inner.copy()
                result.set(side, avg.copy())
                return result
    return None


def exact_empty_percentage(sql: str, release: Release) -> str:
    """Rewrite only a recognized whole share. Never execute, approve, or invent an empty default."""
    if "coalesce" not in sql.casefold():
        return sql
    try:
        if not _safe(sql, release):
            return sql
        (tree,) = sqlglot.parse(sql, read="trino")
        if (
            not isinstance(tree, exp.Select)
            or len(tree.expressions) != 1
            or any(n.comments for n in tree.walk())
        ):
            return sql
        target = tree.expressions[0].unalias().unnest()
        if type(target) is exp.Cast and target.to.is_type(exp.DataType.Type.BIGINT):
            target = target.this.unnest()
        measure = _without_default(target)
        if measure is None:
            return sql
        # The existing recognizer accepts only total CASE indicators
        # and count_if / nullif(count(*),0). No nullable denominator change.
        exact = _ratio(exp.Round(this=measure))
        if exact is None:
            return sql
        bounds = _span(sql, target)
        if bounds is None:
            return sql
        replacement = sqlglot.parse_one("COALESCE(0,0)", read="trino")
        replacement.set("this", exact)
        target.replace(replacement)
        formula = replacement.sql(dialect="trino", unsupported_level=sqlglot.ErrorLevel.RAISE)
        revised = sql[: bounds[0]] + formula + sql[bounds[1] :]
        if sqlglot.parse(revised, read="trino") == [tree] and _safe(revised, release):
            return revised
    except (SqlglotError, ValueError, RecursionError):
        pass
    return sql
