"""Opt-in whole-number drafting for scoped event releases. No execution or retries."""

from __future__ import annotations

import re
from decimal import Decimal

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError
from sqlglot.tokenizer_core import TokenType

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.ranked_window import INSTRUCTIONS, compile_window
from ontaix_engine.analytics.scoped_draft import (
    Release,
    _catalog,
    direct_checks,
    draft_scalar,
)
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.aggregate import single_aggregate
from ontaix_engine.native.chat_model import ChatModel
from ontaix_engine.native.metadata_source import MetadataSource
from ontaix_engine.provider_json import unit_score
from ontaix_engine.validation import resolve_drafted_sql

GUIDANCE = """For a whole number, identify the eligible rows, ranking measure and
reported measure separately. A conditional measure can be zero. Do not remove
a group or date with zero qualifying units unless eligibility requires that.
Use every observed date when asked to rank windows ending on any activity.
A net amount sums the signed cents on the requested rows. Never infer an
unlisted fee, price, exchange rate or other fact.
Use explicit column lists. A repeated table, two CTEs over it or a subquery
over it do not create an approved join. For independent conditions within
one table, carry flags with conditional counts, MIN or MAX in a partition.
Rank within a category after grouping to one row per entity and category.
Carry required totals through that ranking, then regroup once per entity.
For two tables, use the direct parent key link, preserving unmatched parents
when needed. Separate aggregation, window functions and filtering into stages.
Compare rational quantities by cross products with sufficiently wide types and
positive denominators. Use DECIMAL(38,0) for large integer products.
For nearest whole percentages, project a boolean per eligible unit, then
use this outer aggregate with that flag as a simple column
ROUND(100.0*COUNT_IF(flag)/NULLIF(COUNT(*),0),0).
Use 10000.0 for basis points. Avoid averaging decimal indicators before
scaling. Use a zero fallback only if specified. For other complex ratios
use an inner one-row result before the required scalar outer aggregate."""


def _safe(sql: str, release: Release) -> bool:
    if not direct_checks(sql, release):
        return False
    check, tree = resolve_drafted_sql(sql, _catalog(release))
    return check.ok and single_aggregate(tree)


def _literal(node: object, text: str) -> bool:
    return (
        isinstance(node, exp.Literal)
        and node.is_number
        and re.fullmatch(re.escape(text) + r"(?:\.0+)?", node.this) is not None
    )


def _rounded(expr: exp.Expr) -> exp.Expr | None:
    if isinstance(expr, exp.Round) and set(expr.args) <= {"this", "decimals"}:
        places = expr.args.get("decimals")
        if places is None or places == exp.Literal.number(0):
            return expr.this.unnest()
    if isinstance(expr, exp.Floor) and isinstance(expr.this, exp.Add):
        if expr.this.expression == exp.Literal.number("0.5"):
            return expr.this.this.unnest()
    return None


def _indicator(node: exp.Expr) -> exp.Expr | None:
    # Only a total 0/1 mapping includes every row, even when the test is NULL.
    if not isinstance(node, exp.Avg) or not isinstance(node.this, exp.Case):
        return None
    case = node.this
    branches = case.args.get("ifs", [])
    if case.this is not None or len(branches) != 1 or not _literal(case.args.get("default"), "0"):
        return None
    if not _literal(branches[0].args.get("true"), "1"):
        return None
    return branches[0].this


def _ratio(node: exp.Expr) -> exp.Expr | None:
    inner = _rounded(node)
    if inner is None:
        return None
    divided = isinstance(inner, exp.Div)
    if divided:
        if inner.expression != sqlglot.parse_one("NULLIF(COUNT(*), 0)", read="trino"):
            return None
        inner = inner.this.unnest()
    if not isinstance(inner, exp.Mul):
        return None
    for literal, measure in ((inner.this, inner.expression), (inner.expression, inner.this)):
        scale = next((k for k in ("100", "10000") if _literal(literal, k)), None)
        if scale is None:
            continue
        if divided:
            if not isinstance(measure, exp.CountIf) or set(measure.args) != {"this"}:
                return None
            predicate = measure.this
        else:
            predicate = _indicator(measure)
        if predicate is None or any(
            not isinstance(
                n,
                (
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
                ),
            )
            for n in predicate.walk()
        ):
            return None
        # For n successes among d rows, round half up by taking floor((2*n*s+d)/(2*d)).
        # Remove the remainder before dividing. No intermediate division scale
        # can move a result across the half-unit boundary. The largest BIGINT
        # count scaled by 20,000 still fits within 38 decimal digits.
        n = "CAST(COUNT_IF(TRUE) AS DECIMAL(38,0))"
        d = "CAST(NULLIF(COUNT(*),0) AS DECIMAL(38,0))"
        top = f"({n}*{scale}*2+{d})"
        bottom = f"({d}*2)"
        value = sqlglot.parse_one(
            f"CAST(({top}-{top}%{bottom})/{bottom} AS BIGINT)",
            read="trino",
        )
        for test in value.find_all(exp.CountIf):
            test.set("this", predicate.copy())
        return value
    return None


def _span(sql: str, target: exp.Expr) -> tuple[int, int] | None:
    """Locate a unique matching call. Preserve spelling everywhere else."""
    name = "ROUND" if isinstance(target, exp.Round) else "FLOOR"
    tokens = sqlglot.tokenize(sql, read="trino")
    stack = []
    matches = []
    for i, token in enumerate(tokens):
        if token.token_type == TokenType.L_PAREN:
            stack.append(i)
        elif token.token_type == TokenType.R_PAREN:
            if not stack:
                return None
            opening = stack.pop()
            if opening == 0:
                continue
            func = tokens[opening - 1]
            if func.token_type != TokenType.VAR or func.text.upper() != name:
                continue
            start = func.start
            end = token.end + 1
            if sqlglot.parse(sql[start:end], read="trino") == [target]:
                matches.append((start, end))
    return matches[0] if not stack and len(matches) == 1 else None


def precise_ratio(sql: str, release: Release) -> str:
    """Compile a narrowly recognized whole percentage. The caller still validates and plans."""
    try:
        if not _safe(sql, release):
            return sql
        (tree,) = sqlglot.parse(sql, read="trino")
        if not isinstance(tree, exp.Select) or any(n.comments for n in tree.walk()):
            return sql
        target = tree.expressions[0].unalias().unnest()
        while isinstance(target, (exp.Cast, exp.Coalesce)):
            target = target.this.unnest()
        replacement = _ratio(target)
        if replacement is None:
            return sql
        bounds = _span(sql, target)
        if bounds is None:
            return sql
        start, end = bounds
        target.replace(replacement)
        formula = replacement.sql(dialect="trino", unsupported_level=sqlglot.ErrorLevel.RAISE)
        fixed = sql[:start] + formula + sql[end:]
        if sqlglot.parse(fixed, read="trino") == [tree] and _safe(fixed, release):
            return fixed
    except (SqlglotError, ValueError, RecursionError):
        pass
    return sql


class _IntegerModel:
    def __init__(self, model: ChatModel, release: Release):
        self.model = model
        self.release = release

    def complete_json(self, system: str, user: str) -> dict:
        instruction = system + "\n" + GUIDANCE
        if isinstance(self.release, EventRelease):
            instruction += "\n" + INSTRUCTIONS
        proposal = self.model.complete_json(instruction, user)
        if "window" in proposal:
            if (
                not isinstance(self.release, EventRelease)
                or set(proposal) - {"answerable", "missing", "sql", "window", "confidence"}
                or proposal.get("answerable") is not True
                or proposal.get("missing") != []
                or "sql" not in proposal
                or proposal["sql"] is not None
                or not isinstance(proposal["window"], dict)
                or ("confidence" in proposal and unit_score(proposal["confidence"]) is None)
            ):
                return {}
            try:
                compiled = compile_window(proposal["window"], self.release)
            except ValueError:
                return {}
            clean = dict(proposal, sql=compiled)
            del clean["window"]
            return clean
        sql = proposal.get("sql")
        if proposal.get("answerable") is True and isinstance(sql, str):
            return dict(proposal, sql=precise_ratio(sql, self.release))
        return proposal


def draft_integer(
    question: str, release: Release, model: ChatModel, source: MetadataSource
) -> DraftedQuery | DraftRefused:
    """Draft once against a row-scoped release. Require a verified integral result at execution.

    The data plane must enforce row visibility and bounds, run all source checks and
    validate the actual numeric type, including integral DECIMAL values.
    """
    return draft_scalar(question, release, _IntegerModel(model, release), source)


def integer_cell(rows: object) -> int:
    """Check one whole value from a typed driver, without converting strings or rounding."""
    if (
        isinstance(rows, (list, tuple))
        and len(rows) == 1
        and isinstance(rows[0], (list, tuple))
        and len(rows[0]) == 1
    ):
        cell = rows[0][0]
        if type(cell) is int and abs(cell) < 10**38:
            return cell
        if (
            type(cell) is Decimal
            and cell.is_finite()
            and cell.adjusted() < 38
            and cell == cell.to_integral_value()
        ):
            return int(cell)
        if type(cell) is float and cell.is_integer() and abs(cell) < 2**53:
            return int(cell)
    raise ValueError("Expected one exact integral cell")
