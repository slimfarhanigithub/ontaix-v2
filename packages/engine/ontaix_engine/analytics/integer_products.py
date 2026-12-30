"""An opt-in comparison of two integer products with checked source types."""

from __future__ import annotations

import re

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError
from sqlglot.tokenizer_core import TokenType

from ontaix_engine.analytics.exact_means import draft_mean_report
from ontaix_engine.analytics.precise_draft import _safe
from ontaix_engine.analytics.scoped_draft import Release, _checked
from ontaix_engine.analytics.weighted_rates import Sources, _integer, _sources
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.chat_model import ChatModel
from ontaix_engine.native.metadata_source import MetadataSource

_COMPARISONS = (exp.LT, exp.LTE, exp.GT, exp.GTE, exp.EQ, exp.NEQ)
_ALLOWED = (
    *_COMPARISONS,
    exp.Select,
    exp.Alias,
    exp.Identifier,
    exp.Column,
    exp.Table,
    exp.TableAlias,
    exp.Subquery,
    exp.From,
    exp.Where,
    exp.Group,
    exp.Having,
    exp.Order,
    exp.Ordered,
    exp.Paren,
    exp.Sum,
    exp.Case,
    exp.If,
    exp.Coalesce,
    exp.Literal,
    exp.Mul,
    exp.Sub,
    exp.Window,
    exp.WindowSpec,
    exp.TimestampTrunc,
    exp.Var,
)


def _proven(node: exp.Expr, sources: Sources) -> bool:
    """Track BIGINT projections only. Never infer a type from a field name."""
    node = node.unnest()
    if type(node) is exp.Column:
        return _integer(node, sources)
    if type(node) is exp.Sub:
        return all(type(c) is exp.Column and _integer(c, sources) for c in (node.this, node.expression))
    if type(node) is exp.Coalesce and node.expressions == [exp.Literal.number(0)]:
        return _proven(node.this, sources)
    if type(node) is exp.Window:
        node = node.this
    return type(node) is exp.Sum and type(node.this) is exp.Column and _integer(node.this, sources)


def _canonical(sql: str, tree: exp.Select) -> bool:
    # SQLGlot can normalize vendor aliases or missing arguments before
    # type inference. Only accept the original Trino function spelling.
    tokens = sqlglot.tokenize(sql, read="trino")
    for a, b in zip(tokens, tokens[1:], strict=False):
        if (a.token_type in (TokenType.L_PAREN, TokenType.COMMA) and b.token_type == TokenType.COMMA) or (
            a.token_type == TokenType.COMMA and b.token_type == TokenType.R_PAREN
        ):
            return False
    for node in tree.find_all(exp.Coalesce, exp.Sum):
        start, end = node.meta.get("start"), node.meta.get("end")
        if type(start) is not int or type(end) is not int:
            return False
        spelling = sql[start : end + 1]
        if not spelling.isascii() or spelling.upper() != node.sql_name():
            return False
    return True


def _comparison(tree: exp.Select) -> exp.Expr | None:
    if len(tree.expressions) != 1 or tree.args.get("group") or tree.args.get("having"):
        return None
    if any(n.comments or type(n) not in _ALLOWED for n in tree.walk()):
        return None
    if any(alias.columns for alias in tree.find_all(exp.TableAlias)):
        return None
    for query in tree.find_all(exp.Select):
        names = [e.output_name.casefold() for e in query.expressions]
        if len(set(names)) != len(names):
            return None
    result = tree.expressions[0].unalias()
    if type(result) is exp.Coalesce and result.expressions == [exp.Literal.number(0)]:
        result = result.this
    if type(result) is not exp.Sum:
        return None
    if tree.args.get("where") and type(result.this) is exp.Column:
        return tree.args["where"].this
    choice = result.this
    if type(choice) is exp.Case and not tree.args.get("where") and choice.this is None:
        branches = choice.args.get("ifs", [])
        if len(branches) == 1:
            return branches[0].this
    return None


def _factor(side: exp.Expr, sources: Sources) -> exp.Literal | None:
    if type(side) is not exp.Mul:
        return None
    for column, literal in ((side.this, side.expression), (side.expression, side.this)):
        if (
            type(column) is exp.Column
            and _integer(column, sources)
            and type(literal) is exp.Literal
            and literal.is_number
            and re.fullmatch(r"[1-9][0-9]{0,18}", literal.this)
            and int(literal.this) < 2**63
        ):
            return literal
    return None


def widen_products(sql: str, release: Release) -> str:
    """Only widen literal factors. Prior sums and differences retain their original bounds."""
    if len(sql) > 12000 or sql.count("*") != 2:
        return sql
    try:
        r = _checked(release)
        if not _safe(sql, r):
            return sql
        (tree,) = sqlglot.parse(sql, read="trino")
        if type(tree) is not exp.Select or not _canonical(sql, tree):
            return sql
        comparison = _comparison(tree)
        if comparison is None or type(comparison) not in _COMPARISONS:
            return sql
        sources = _sources(tree, comparison, r, prove=_proven)
        if not sources:
            return sql
        changes = []
        for side in (comparison.this, comparison.expression):
            literal = _factor(side, sources)
            if literal is None:
                return sql
            start, end = literal.meta.get("start"), literal.meta.get("end")
            if type(start) is not int or type(end) is not int or sql[start : end + 1] != literal.this:
                return sql
            # A signed 64-bit value times a positive signed 64-bit factor fits
            # in 38 decimal digits. The cast must precede multiplication.
            text = f"CAST({literal.this} AS DECIMAL(19,0))"
            changes.append((start, end + 1, text))
            literal.replace(sqlglot.parse_one(text, read="trino"))
        fixed = sql
        for start, stop, text in sorted(changes, reverse=True):
            fixed = fixed[:start] + text + fixed[stop:]
        if len(fixed) <= 12000 and sqlglot.parse(fixed, read="trino") == [tree] and _safe(fixed, r):
            return fixed
    except (SqlglotError, ValueError, RecursionError):
        pass
    return sql


class _Products:
    def __init__(self, model: ChatModel, release: Release):
        self.model = model
        self.release = release

    def complete_json(self, system: str, user: str) -> dict:
        proposal = self.model.complete_json(system, user)
        if (
            type(proposal) is dict
            and proposal.get("answerable") is True
            and isinstance(proposal.get("sql"), str)
            and proposal.get("missing") == []
            and not set(proposal) - {"answerable", "missing", "sql", "confidence"}
        ):
            return dict(proposal, sql=widen_products(proposal["sql"], self.release))
        return proposal


def draft_product_report(
    question: str, release: Release, model: ChatModel, source: MetadataSource
) -> DraftedQuery | DraftRefused:
    """One optional attempt using the existing plan and authorization checks."""
    r = _checked(release)
    return draft_mean_report(question, r, _Products(model, r), source)
