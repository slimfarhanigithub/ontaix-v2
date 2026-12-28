"""Translate supported aggregate window filters while preserving every frame and row."""

from __future__ import annotations

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError
from sqlglot.tokenizer_core import TokenType

from ontaix_engine.analytics.precise_draft import _safe
from ontaix_engine.analytics.projected_percentages import draft_projected_report
from ontaix_engine.analytics.scoped_draft import Release
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.chat_model import ChatModel
from ontaix_engine.native.metadata_source import MetadataSource

_SIMPLE = (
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
    exp.In,
)


def _conditional(node: exp.Filter) -> exp.Expr | None:
    fn = node.this
    if type(fn) not in (exp.Min, exp.Max, exp.Sum, exp.Avg, exp.Count) or fn.expressions:
        return None
    if not isinstance(node.expression, exp.Where):
        return None
    test = node.expression.this
    if not isinstance(test, exp.Expr) or any(type(n) not in _SIMPLE for n in test.walk()):
        return None
    # COUNT(*) counts selected rows, including those with null fields.
    # All other supported forms ignore null arguments. A false or
    # unknown condition contributes null without dropping a frame row.
    if isinstance(fn, exp.Count) and fn.this == exp.Star():
        value = exp.Literal.number(1)
    elif isinstance(fn.this, exp.Column) and not fn.this.is_star:
        value = fn.this.copy()
    else:
        return None
    updated = fn.copy()
    updated.set("this", exp.Case().when(test.copy(), value))
    return updated


def _spans(sql: str) -> dict[int, int]:
    """Map each candidate aggregate call start to the end of its FILTER clause."""
    tokens = sqlglot.tokenize(sql, read="trino")
    stack = []
    pairs = {}
    for i, token in enumerate(tokens):
        if token.token_type == TokenType.COMMA and (
            not i
            or i + 1 == len(tokens)
            or tokens[i - 1].token_type in (TokenType.COMMA, TokenType.L_PAREN)
            or tokens[i + 1].token_type == TokenType.R_PAREN
        ):
            return {}
        if token.token_type == TokenType.L_PAREN:
            stack.append(i)
        elif token.token_type == TokenType.R_PAREN:
            if not stack:
                return {}
            pairs[stack.pop()] = i
    if stack:
        return {}
    result = {}
    for opening, closing in pairs.items():
        if (
            opening > 0
            and tokens[opening - 1].token_type == TokenType.VAR
            and closing + 2 in pairs
            and tokens[closing + 1].token_type == TokenType.FILTER
        ):
            result[tokens[opening - 1].start] = tokens[pairs[closing + 2]].end + 1
    return result


def compile_window_filters(sql: str, release: Release) -> str:
    """Compile supported forms or return the original unchanged. The caller must still check the plan."""
    if "filter" not in sql.casefold():
        return sql
    try:
        if not _safe(sql, release):
            return sql
        (tree,) = sqlglot.parse(sql, read="trino")
        if not isinstance(tree, exp.Select) or any(n.comments for n in tree.walk()):
            return sql
        targets = [node.this for node in tree.find_all(exp.Window) if isinstance(node.this, exp.Filter)]
        if not targets:
            return sql
        spans = _spans(sql)
        changes = []
        for target in targets:
            replacement = _conditional(target)
            start = target.this.meta.get("start")
            if replacement is None or type(start) is not int or start not in spans:
                return sql
            end = spans[start]
            if sqlglot.parse(sql[start:end], read="trino") != [target]:
                return sql
            generated = replacement.sql(dialect="trino", unsupported_level=sqlglot.ErrorLevel.RAISE)
            changes.append((start, end, generated))
            target.replace(replacement)
        fixed = sql
        last = len(sql)
        for start, end, rendered in sorted(changes, reverse=True):
            if end > last:
                return sql
            fixed = fixed[:start] + rendered + fixed[end:]
            last = start
        if sqlglot.parse(fixed, read="trino") == [tree] and _safe(fixed, release):
            return fixed
    except (SqlglotError, ValueError, RecursionError):
        pass
    return sql


class _Filtered:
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
            return dict(proposal, sql=compile_window_filters(proposal["sql"], self.release))
        return proposal


def draft_filtered_report(
    question: str, release: Release, model: ChatModel, source: MetadataSource
) -> DraftedQuery | DraftRefused:
    """One optional scoped attempt. No retries, execution or inference about the intended filter."""
    return draft_projected_report(question, release, _Filtered(model, release), source)
