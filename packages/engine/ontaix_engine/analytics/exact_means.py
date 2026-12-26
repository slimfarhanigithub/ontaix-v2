"""An opt-in exact comparison for two grouped means of released integer totals."""

from __future__ import annotations

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from ontaix_engine.analytics.active_weeks import draft_week_report
from ontaix_engine.analytics.precise_draft import _safe
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native.chat_model import ChatModel
from ontaix_engine.native.metadata_source import MetadataSource


def _direct(query: exp.Select) -> exp.Expr | None:
    source = query.args.get("from_")
    if not source or query.args.get("joins") or query.args.get("laterals"):
        return None
    item = source.this
    if item.alias_column_names or item.args.get("pivots"):
        return None
    return item


def _input(query: exp.Select, tree: exp.Select) -> exp.Select | None:
    source = _direct(query)
    if isinstance(source, exp.Subquery):
        return source.this if type(source.this) is exp.Select else None
    group = tree.args.get("with_")
    if (
        not isinstance(source, exp.Table)
        or source.db
        or source.catalog
        or not group
        or group.args.get("recursive")
    ):
        return None
    eligible = [c for c in group.expressions if c.alias.casefold() == source.name.casefold()]
    if len(eligible) != 1 or eligible[0].alias_column_names:
        return None
    value = eligible[0].this
    return value if type(value) is exp.Select else None


def _alias(query: exp.Select, column: exp.Expr) -> exp.Alias | None:
    if type(column) is not exp.Column or column.table or column.is_star:
        return None
    fields = [a for a in query.expressions if a.alias_or_name.casefold() == column.name.casefold()]
    if len(fields) != 1 or type(fields[0]) is not exp.Alias:
        return None
    return fields[0]


def _integer(daily: exp.Select, arg: exp.Expr, r: Release) -> bool:
    field = _alias(daily, arg)
    source = _direct(daily)
    release = r.detail if isinstance(r, RelatedRelease) else r
    if field is None or not isinstance(source, exp.Table):
        return False
    if ".".join([source.catalog, source.db, source.name]).casefold() != release.table.casefold():
        return False
    total = field.this
    return (
        type(total) is exp.Sum
        and type(total.this) is exp.Column
        and not total.this.table
        and total.this.name.casefold() in {v.casefold() for v in release.fields[4:6]}
    )


def _filtered(field: exp.Alias, kind: type) -> bool:
    expr = field.this
    return (
        isinstance(expr, exp.Filter)
        and type(expr.this) is kind
        and isinstance(expr.expression, exp.Where)
        and all(
            type(n)
            in (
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
                exp.Between,
                exp.DayOfWeekIso,
            )
            for n in expr.expression.this.walk()
        )
    )


def _average(column: exp.Expr, group: exp.Select, daily: exp.Select, r: Release, name: str) -> tuple | None:
    field = _alias(group, column)
    if field is None or not _filtered(field, exp.Avg):
        return None
    original = field.this
    arg = original.this.this
    if not _integer(daily, arg, r):
        return None
    # AVG discards null arguments. COUNT(column) preserves that
    # denominator and SUM remains null if no value qualifies.
    count = original.copy()
    count.set("this", exp.Count(this=arg.copy(), big_int=True))
    widened = sqlglot.parse_one("CAST(x AS DECIMAL(38,0))", read="trino")
    widened.set("this", arg.copy())
    original.set("this", exp.Sum(this=widened))
    group.append("expressions", exp.alias_(count, name))
    return column.copy(), exp.column(name)


def _transform(tree: exp.Select, r: Release) -> bool:
    if (
        len(tree.expressions) != 1
        or not tree.args.get("where")
        or tree.args.get("group")
        or any(
            n.comments or isinstance(n, (exp.Star, exp.TableSample, exp.Window, exp.SetOperation))
            for n in tree.walk()
        )
    ):
        return False
    group = _input(tree, tree)
    if group is None or group.args.get("with_") or not group.args.get("group"):
        return False
    daily = _input(group, tree)
    if daily is None or daily.args.get("with_") or not daily.args.get("group"):
        return False
    if len(list(tree.find_all(exp.Select))) != 3:
        return False
    comparison = tree.args["where"].this
    if type(comparison) not in (exp.LT, exp.LTE, exp.GT, exp.GTE, exp.EQ, exp.NEQ):
        return False
    if type(comparison.this) is not exp.Column or type(comparison.expression) is not exp.Column:
        return False
    # Only a final comparison may consume the two averages. Do not change
    # the reported measure or influence which groups are retained earlier.
    names = {n.name.casefold() for n in (comparison.this, comparison.expression)}
    reported = tree.expressions[0].unalias()
    if type(reported) is exp.Coalesce and reported.expressions == [exp.Literal.number(0)]:
        reported = reported.this
    if (
        len(names) != 2
        or type(reported) is not exp.Sum
        or type(reported.this) is not exp.Column
        or reported.this.name.casefold() in names
    ):
        return False
    if any(n.name.casefold() in {"_mean_n1", "_mean_n2"} for n in tree.find_all(exp.Identifier)):
        return False
    for query in (tree, group):
        if any(query.args.get(k) for k in ("distinct", "limit", "offset", "order", "having", "qualify")):
            return False
    left = _average(comparison.this, group, daily, r, "_mean_n1")
    right = _average(comparison.expression, group, daily, r, "_mean_n2")
    if not left or not right:
        return False
    comparison.set("this", exp.Mul(this=left[0], expression=right[1]))
    comparison.set("expression", exp.Mul(this=right[0], expression=left[1]))
    return True


def compare_exact_means(sql: str, release: Release) -> str:
    """Compare exact means only on specific request and under the existing decimal bounds."""
    if "filter" not in sql.casefold():
        return sql
    try:
        r = _checked(release)
        if not _safe(sql, r):
            return sql
        (tree,) = sqlglot.parse(sql, read="trino")
        if not isinstance(tree, exp.Select) or not _transform(tree, r):
            return sql
        fixed = tree.sql(dialect="trino", unsupported_level=sqlglot.ErrorLevel.RAISE)
        if sqlglot.parse(fixed, read="trino") == [tree] and _safe(fixed, r):
            return fixed
    except (SqlglotError, ValueError, RecursionError):
        pass
    return sql


class _Exact:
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
            return dict(proposal, sql=compare_exact_means(proposal["sql"], self.release))
        return proposal


def draft_mean_report(
    question: str, release: Release, model: ChatModel, source: MetadataSource
) -> DraftedQuery | DraftRefused:
    """One optional attempt for requests comparing unrounded means of integer totals."""
    r = _checked(release)
    return draft_week_report(question, r, _Exact(model, r), source)
