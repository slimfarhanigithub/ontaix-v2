"""Exact final rounding of two explicitly zero-defaulted COUNT_IF rates."""

from __future__ import annotations

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError
from sqlglot.tokenizer_core import TokenType

from ontaix_engine.analytics.precise_draft import _safe
from ontaix_engine.analytics.scoped_draft import Release
from ontaix_engine.analytics.weighted_rates import _strip, _tokens

# Keep integer quotients and fractional remainders separate. For a maximum
# BIGINT denominator, its square fits DECIMAL(38,0), twice its square does
# not. Compare ABS(r) with m-ABS(r). With an exact half, move away from zero
# only when the remainder has the sign of z or the whole part is zero.
_DIFFERENCE = """
SELECT z + CASE WHEN ABS(r) > m - ABS(r) OR
    (ABS(r) = m - ABS(r) AND ((r > 0 AND z >= 0) OR (r < 0 AND z <= 0)))
    THEN IF(r < 0, -1, 1) ELSE 0 END AS result_rate
FROM (
    SELECT CAST((scaled_a-x)/b AS DECIMAL(38,0)) - CAST((scaled_c-y)/d AS DECIMAL(38,0)) AS z,
           x*d-y*b AS r, b*d AS m
    FROM (
        SELECT scaled_a, b, scaled_c, d, scaled_a%b AS x, scaled_c%d AS y
        FROM (
            SELECT IF(db=0,0,na*{scale}) AS scaled_a, GREATEST(db,1) AS b,
                   IF(dd=0,0,nc*{scale}) AS scaled_c, GREATEST(dd,1) AS d
            FROM (
                SELECT CAST(left_num AS DECIMAL(38,0)) AS na, CAST(left_den AS DECIMAL(38,0)) AS db,
                       CAST(right_num AS DECIMAL(38,0)) AS nc, CAST(right_den AS DECIMAL(38,0)) AS dd
                FROM rate_input
            ) AS measures
        ) AS scaled
    ) AS parts
) AS totals
"""
_CONDITIONS = (
    exp.Column,
    exp.Identifier,
    exp.Literal,
    exp.Boolean,
    exp.Null,
    exp.Paren,
    exp.Is,
    exp.Not,
    exp.And,
    exp.Or,
    exp.EQ,
    exp.NEQ,
    exp.GT,
    exp.GTE,
    exp.LT,
    exp.LTE,
    exp.RegexpLike,
)


def _count(node: exp.Expr) -> bool:
    return (
        type(node) is exp.CountIf
        and set(node.args) == {"this"}
        and all(type(n) in _CONDITIONS for n in node.this.walk())
    )


def _simple(query: exp.Select) -> bool:
    return all(not v or k in {"expressions", "from_", "with_"} for k, v in query.args.items())


def _plain(query: exp.Select, name: str) -> bool:
    source = query.args["from_"].this
    return type(source) is exp.Table and source == exp.to_table(name)


def _physical(query: exp.Select) -> bool:
    source = query.args["from_"].this
    return (
        type(source) is exp.Table
        and bool(source.catalog and source.db)
        and all(not v or k in {"this", "db", "catalog", "alias"} for k, v in source.args.items())
    )


def _inputs(tree: exp.Select, owner: exp.Select, cols: list[exp.Expr]) -> bool:
    if len(tree.expressions) != 1 or len(owner.expressions) != 1:
        return False
    outer = _strip(tree.expressions[0])
    alias = owner.expressions[0].alias
    if not alias or not isinstance(outer, exp.Sum) or outer.this != exp.column(alias):
        return False
    if not tree.ctes:
        sub = tree.args["from_"].this
        return (
            isinstance(sub, exp.Subquery)
            and sub.this is owner
            and _physical(owner)
            and all(_count(n) for n in cols)
        )
    if len(tree.ctes) != 2:
        return False
    first, second = tree.ctes
    if second.this is not owner or not _plain(tree, second.alias) or not _plain(owner, first.alias):
        return False
    if (
        first.alias.casefold() == second.alias.casefold()
        or type(first.this) is not exp.Select
        or not _physical(first.this)
    ):
        return False
    fields = first.this.expressions
    if len(fields) != 4 or not all(_count(_strip_count(f.unalias())) for f in fields):
        return False
    names = {f.alias for f in fields}
    return (
        len({name.casefold() for name in names}) == 4
        and "" not in names
        and all(c == exp.column(c.name) and c.name in names for c in cols)
    )


def _strip_count(node: exp.Expr) -> exp.Expr:
    if type(node) is exp.Coalesce and node.expressions == [exp.Literal.number(0)]:
        return node.this
    return node


def _rate(node: exp.Expr) -> tuple[exp.Expr, exp.Expr] | None:
    if type(node) is not exp.Coalesce or type(node.this) is not exp.Div:
        return None
    numerator, denominator = node.this.this, node.this.expression
    if type(numerator) is not exp.Cast or type(denominator) is not exp.Nullif:
        return None
    x, y = numerator.this, denominator.this
    canonical = sqlglot.parse_one("COALESCE(CAST(n AS DOUBLE) / NULLIF(d,0),0.0)", read="trino")
    for p in list(canonical.find_all(exp.Column)):
        p.replace((x if p.name == "n" else y).copy())
    return (x, y) if canonical == node else None


def _normalized(sql: str):
    return [
        (kind, text.upper() if kind in (TokenType.VAR, TokenType.DOUBLE) else text)
        for kind, text in _tokens(sql)
    ]


def exact_rate_difference(sql: str, release: Release) -> str:
    """Only for an explicitly exact integer report with one final rounding."""
    try:
        if len(sql) > 12000 or not _safe(sql, release):
            return sql
        (tree,) = sqlglot.parse(sql, read="trino")
        if not isinstance(tree, exp.Select) or any(
            n.comments
            or isinstance(n, exp.TableSample)
            or (isinstance(n, exp.Select) and not _simple(n))
            or (isinstance(n, exp.TableAlias) and n.args.get("columns"))
            or (isinstance(n, exp.With) and (n.args.get("recursive") or n is not tree.args.get("with_")))
            for n in tree.walk()
        ):
            return sql
        if _normalized(sql) != _normalized(tree.sql("trino", unsupported_level=sqlglot.ErrorLevel.RAISE)):
            return sql
        (target,) = tree.find_all(exp.Round)
        owner = target.find_ancestor(exp.Select)
        if (
            owner is None
            or owner.expressions[0].unalias() is not target
            or set(target.args) != {"this", "decimals"}
            or target.args["decimals"] != exp.Literal.number(0)
            or not isinstance(target.this, exp.Mul)
        ):
            return sql
        scale = target.this.this
        diff = target.this.expression.unnest()
        if (
            scale not in (exp.Literal.number("100.0"), exp.Literal.number("10000.0"))
            or type(diff) is not exp.Sub
        ):
            return sql
        left, right = _rate(diff.this), _rate(diff.expression)
        if not left or not right or not _inputs(tree, owner, [*left, *right]):
            return sql
        values = dict(zip(("left_num", "left_den", "right_num", "right_den"), (*left, *right), strict=True))
        replacement = sqlglot.parse_one(_DIFFERENCE.format(scale=scale.this[:-2]), read="trino")
        (source,) = replacement.find_all(exp.Table)
        for col in list(replacement.find_all(exp.Column)):
            if col.name in values:
                col.replace(values[col.name].copy())
        # Never search the caller's subtree for template placeholders.
        source.replace(owner.args["from_"].this.copy())
        replacement.expressions[0].set("alias", owner.expressions[0].args["alias"].copy())
        owner.replace(replacement)
        fixed = tree.sql(dialect="trino", unsupported_level=sqlglot.ErrorLevel.RAISE)
        if len(fixed) <= 12000 and sqlglot.parse(fixed, read="trino") == [tree] and _safe(fixed, release):
            return fixed
    except (SqlglotError, ValueError, RecursionError, KeyError, IndexError):
        pass
    return sql
