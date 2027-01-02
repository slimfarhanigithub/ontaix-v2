"""An opt-in correction for whole shares of a proven binary projection."""

from __future__ import annotations

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from ontaix_engine.analytics.concise_draft import draft_concise_report
from ontaix_engine.analytics.precise_draft import _indicator, _literal, _ratio, _rounded, _safe, _span
from ontaix_engine.analytics.scoped_draft import Release
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.chat_model import ChatModel
from ontaix_engine.native.metadata_source import MetadataSource


def _projection(tree: exp.Select, column: exp.Column) -> bool:
    """Follow one direct relation. A column name alone never proves that it is a flag."""
    source = tree.args.get("from_")
    if not source or tree.args.get("joins") or tree.args.get("laterals"):
        return False
    relation = source.this
    if relation.alias_column_names or relation.args.get("pivots") or column.db or column.catalog:
        return False
    if column.table and column.table.casefold() != relation.alias_or_name.casefold():
        return False
    group = tree.args.get("with_")
    if group and group.args.get("recursive"):
        return False
    if isinstance(relation, exp.Subquery):
        query = relation.this
    elif isinstance(relation, exp.Table) and group and not relation.db and not relation.catalog:
        matches = [c for c in group.expressions if c.alias.casefold() == relation.name.casefold()]
        if len(matches) != 1 or matches[0].alias_column_names:
            return False
        query = matches[0].this
    else:
        return False
    if not isinstance(query, exp.Select) or any(t.is_star for t in query.expressions):
        return False
    fields = [t for t in query.expressions if t.alias_or_name.casefold() == column.name.casefold()]
    if len(fields) != 1 or not isinstance(fields[0], exp.Alias):
        return False
    aggregate = fields[0].this.unnest()
    if type(aggregate) not in (exp.Max, exp.Min) or aggregate.expressions:
        return False
    # Min and max preserve the set of possible values. The empty
    # aggregate can return NULL and must be excluded from COUNT.
    return _indicator(exp.Avg(this=aggregate.this.copy())) is not None


def _scaled(node: exp.Expr) -> tuple[str, exp.Expr] | None:
    if isinstance(node, exp.Mul):
        for literal, arg in ((node.this, node.expression), (node.expression, node.this)):
            for scale in ("100", "10000"):
                if _literal(literal, scale):
                    return scale, arg.unnest()
    return None


def _average(target: exp.Expr) -> tuple[str, exp.Column] | None:
    if isinstance(target, exp.Floor) and any(target.args.get(k) is not None for k in ("decimals", "to")):
        return None
    inner = _rounded(target)
    if inner is None:
        return None
    if type(inner) is exp.Avg:
        pair = _scaled(inner.this.unnest())
        if pair is None:
            return None
        scale, arg = pair
    else:
        pair = _scaled(inner)
        if pair is None or type(pair[1]) is not exp.Avg:
            return None
        scale, arg = pair[0], pair[1].this.unnest()
    if type(arg) is exp.Cast and arg.to.is_type(exp.DataType.Type.DOUBLE):
        arg = arg.this.unnest()
    return (scale, arg) if type(arg) is exp.Column and not arg.is_star else None


def _formula(scale: str, flag: exp.Column) -> exp.Expr | None:
    # Build the same audited integer quotient as the total-indicator
    # compiler, but preserve AVG's non-null denominator in every term.
    pattern = sqlglot.parse_one(f"ROUND({scale}*COUNT_IF(x=1)/NULLIF(COUNT(*),0))", read="trino")
    test = pattern.find(exp.CountIf)
    if test is None:
        return None
    test.set("this", flag.copy().eq(1))
    value = _ratio(pattern)
    if value is not None:
        for denominator in value.find_all(exp.Count):
            denominator.set("this", flag.copy())
    return value


def exact_projected_percentage(sql: str, r: Release) -> str:
    if "avg" not in sql.casefold():
        return sql
    try:
        if not _safe(sql, r):
            return sql
        (tree,) = sqlglot.parse(sql, read="trino")
        if (
            not isinstance(tree, exp.Select)
            or len(tree.expressions) != 1
            or any(
                n.comments
                or isinstance(n, exp.TableSample)
                or (isinstance(n, exp.Literal) and n.is_number and len(n.this) > 38)
                for n in tree.walk()
            )
        ):
            return sql
        target = tree.expressions[0].unalias().unnest()
        if (
            type(target) is exp.Coalesce
            and len(target.expressions) == 1
            and _literal(target.expressions[0], "0")
        ):
            target = target.this.unnest()
        if type(target) is exp.Cast and target.to.is_type(exp.DataType.Type.BIGINT):
            target = target.this.unnest()
        share = _average(target)
        if not share or not _projection(tree, share[1]):
            return sql
        bounds = _span(sql, target)
        value = _formula(*share)
        if bounds is None or value is None:
            return sql
        target.replace(value)
        generated = value.sql(dialect="trino", unsupported_level=sqlglot.ErrorLevel.RAISE)
        revised = sql[: bounds[0]] + generated + sql[bounds[1] :]
        if sqlglot.parse(revised, read="trino") == [tree] and _safe(revised, r):
            return revised
    except (SqlglotError, ValueError, RecursionError):
        pass
    return sql


class _Projected:
    def __init__(self, model: ChatModel, r: Release):
        self.model = model
        self.release = r

    def complete_json(self, system: str, user: str) -> dict:
        proposal = self.model.complete_json(system, user)
        if (
            type(proposal) is dict
            and proposal.get("answerable") is True
            and isinstance(proposal.get("sql"), str)
            and proposal.get("missing") == []
            and not set(proposal) - {"answerable", "missing", "sql", "confidence"}
        ):
            return dict(proposal, sql=exact_projected_percentage(proposal["sql"], self.release))
        return proposal


def draft_projected_report(
    question: str, release: Release, model: ChatModel, source: MetadataSource
) -> DraftedQuery | DraftRefused:
    """Use one concise attempt with entity ranking and both optional percentage corrections."""
    return draft_concise_report(
        question, release, _Projected(model, release), source, entity_ranks=True, exact_fallbacks=True
    )
