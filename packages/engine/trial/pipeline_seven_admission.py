"""Admission of a statement in the hosted comparison, for all five configurations.

`screen` has the signature and the labels of `span_draft_admission.screen`. It differs from that
screen in two places, and both concern one thing: a comparison of a column of a release table
with the same column of the same table, which the shared validator reads as a join of the table
with itself.

Refused here, admitted there. The same comparison written as a set operation:

    SELECT k FROM t WHERE a  INTERSECT  SELECT k FROM t WHERE b
    SELECT k FROM t WHERE a  EXCEPT     SELECT k FROM t WHERE b

INTERSECT keeps a row of one side that equals a row of the other, and EXCEPT one that equals
none: both compare the rows of the two sides column by column, as a join on those columns does.
A statement is refused, as `join`, when an INTERSECT or an EXCEPT, with or without ALL, pairs two
columns that can carry a value of the same column of the same release table, through any
expression, subquery or common table expression. A set operation whose columns cannot be traced
to release columns is refused too. UNION compares nothing and is left alone, and so is a set
operation between columns of two different tables, which the shared validator checks against the
approved relationships.

Admitted here, refused there. That screen admits the match of a relation with a grouped step on
the step's group columns, in the ON of a join or in the WHERE of an EXISTS. The same match is a
test for a row, which adds none and repeats none, in three further forms, where k is a plain
column and the query behind it is grouped on the same column of the same table:

    k IN (SELECT k FROM t ... GROUP BY k ...)             also NOT IN
    k = (SELECT k FROM t ... GROUP BY k ... LIMIT 1)       a scalar subquery
    EXISTS (SELECT 1 FROM t u WHERE u.k = o.k ... GROUP BY u.k ...)

The query may also read one grouped step and hand its group column on, as a common table
expression or a subquery does, and it may group on further columns beside k: a row test repeats
no row whatever the query returns. Every other condition of that screen holds unchanged: the
shared validator reports nothing but such columns, every equality on them has an admitted form,
no other comparison can meet one of them on both of its sides, and the shared screen passes the
statement once these columns count as related to themselves. A side that is not grouped on the
column, a plain join of a table with itself, DISTINCT in place of GROUP BY and a set operation
stay refused.

A negated test is admitted where its plain form is, as that screen admits NOT EXISTS where it
admits EXISTS. The statement is admitted as written: NOT IN keeps the meaning SQL gives it when
the query returns a null, and its figure is scored as it comes.

`finding` words a refusal for a correction step: the label, and what the shared validator names.
It holds names of the authorised schema only, never a row and never a figure.
"""

from __future__ import annotations

from typing import Any, cast

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from ontaix_engine.analytics.scoped_draft import Release, _catalog, _checked, direct_checks
from ontaix_engine.validation import validate_drafted_sql
from trial import shape_policy, span_draft_admission
from trial.span_draft_admission import (
    _COMPARISONS,
    _SELF,
    Origin,
    _admitted,
    _group_key,
    _operands,
    _origin,
    _place,
    _plain,
    _reach,
    _sources,
    _Wide,
)

MAX_FINDING = 600
_UNTRACED = "a set operation that compares rows whose columns cannot be traced to the release"
_LABELS = {
    "parse": "the statement is not read as one Trino SELECT",
    "wildcard": "list explicit columns instead of a wildcard",
    "join": (
        "a join or a comparison that is not an approved relationship. A column may be matched "
        "with the same column of its own table only against a query grouped on that column: "
        "with IN, with = a scalar subquery, with a correlated EXISTS, or by joining a grouped "
        "common table expression on all its group columns; not by a plain self-join, "
        "INTERSECT, EXCEPT or an ungrouped query"
    ),
    "column": "a column outside the authorised schema",
    "table": "a table outside the authorised schema",
    "binding": "the statement does not bind to the authorised schema",
    "scope_or_binding": "the statement does not bind to the authorised schema",
    "result": (
        "return one integer cell from one outer COUNT, COUNT_IF, SUM or AVG, without an outer "
        "GROUP BY, HAVING, window, MAX or MIN; take a maximum or a minimum, or one row per "
        "entity, in an inner query and total it outside"
    ),
    "closed_value": "a status is compared with a value the schema does not list",
}


def screen(sql: str, release: Release) -> str | None:
    """None admits; a label refuses."""
    return explain(sql, release)[0]


def explain(sql: str, release: Release) -> tuple[str | None, str]:
    """The verdict and why: the label and reason of `span_draft_admission.explain`, except
    `join` for a set operation that compares a column with itself, and None for a statement
    that screen refuses only for a row test against a query grouped on the tested column."""
    why, reason = span_draft_admission.explain(sql, release)
    if why is None:
        found = compared(sql)
        return ("join", found) if found else (None, reason)
    if why != "join":
        return why, reason
    return _tested(sql, release, reason)


def _tested(sql: str, release: Release, reason: str) -> tuple[str | None, str]:
    """The verdict on a statement the drafting admission refuses as `join`: admitted when every
    match of a column with itself is a join or an EXISTS that admission admits, or a row test
    against a query grouped on the column, and every other check passes."""
    try:
        checked = _checked(release)
        base = _catalog(checked)
        flagged: set[Origin] = set()
        for error in validate_drafted_sql(sql, base).errors:
            found = _SELF.fullmatch(error)
            if found is None or (found[1], found[2]) != (found[3], found[4]):
                return "join", reason
            flagged.add((found[1].lower(), found[2].lower()))
        (tree,) = sqlglot.parse(sql, read="trino")
        if tree is None or not flagged:
            return "join", reason
        matches, refused = _matches(tree)
        if refused:
            return "join", refused
        if set(matches) != flagged:
            return "join", "a comparison of a column with itself that has no admitted form"
        wide = _Wide(base, set(matches))
        inner = shape_policy.screen(sql, 0, requests=cast(Any, wide))
        if inner == "scope_or_binding":
            return "join", "the statement does not bind once the matches count as approved"
        if inner:
            return inner, f"refused by the shared screen: {inner}"
        if not direct_checks(sql, checked):
            return "closed_value", "refused by the shared screen: closed_value"
    except (SqlglotError, ValueError, KeyError, RecursionError):
        return "join", reason
    return None, f"admitted: {len(matches)} match(es) with a query grouped on the matched column"


def _matches(tree: exp.Expr) -> tuple[list[Origin], str]:
    """The release column behind every admitted match of a column with itself, and "" when no
    other comparison can meet such a column on both of its sides; otherwise why not."""
    if any(isinstance(node, (exp.Intersect, exp.Except)) for node in tree.walk()):
        return [], "a set operation that compares rows"
    if any(join.args.get("using") or join.method for join in tree.find_all(exp.Join)):
        return [], "a join without a plain ON"
    ctes = {cte.alias_or_name.lower(): cte.this for cte in tree.find_all(exp.CTE)}
    found: list[Origin] = []
    others: list[exp.Expr] = []
    for node in tree.find_all(*_COMPARISONS):
        origin, refused = _admitted(node, ctes)
        if origin is None:
            origin = _row_test(node, ctes)
            if origin is None and refused:
                return [], refused
        if origin is None:
            others.append(node)
        else:
            found.append(origin)
    wide = set(found)
    for node in others:
        first, rest = _operands(node)
        left = _reach(first, ctes)
        for other in rest:
            right = _reach(other, ctes)
            if left is None or right is None or left & right & wide:
                return [], "another comparison can meet a matched column on both of its sides"
    return found, ""


def _row_test(node: exp.Expr, ctes: dict[str, exp.Expr]) -> Origin | None:
    """The release column a row test matches with itself, when the test is a plain column
    against a query grouped on that column of the same table: IN, = a scalar subquery, or the
    equality that correlates a grouped EXISTS. None for anything else."""
    if isinstance(node, exp.In):
        query = node.args.get("query")
        if query is None or node.expressions:
            return None
        return _same(_column(node.this, ctes), _grouped(query, ctes))
    if not isinstance(node, exp.EQ):
        return None
    left, right = node.this, node.expression
    for column, other in ((left, right), (right, left)):
        if isinstance(other, exp.Subquery) and isinstance(column, exp.Column):
            return _same(_column(column, ctes), _grouped(other, ctes))
    if isinstance(left, exp.Column) and isinstance(right, exp.Column) and _place(node) == "exists":
        query = node.find_ancestor(exp.Select)
        if query is None or not isinstance(query.parent, exp.Exists):
            return None
        keys = _keys(query)
        if keys is None:
            return None
        for inner, outer in ((left, right), (right, left)):
            holder = inner.find_ancestor(exp.Select)
            if holder is not query or not inner.table or _plain(query, inner) not in keys:
                continue
            if not outer.table or outer.table.lower() in _sources(query):
                continue
            found = _same(_column(outer, ctes), _origin(query, inner.table, inner.name, ctes, 0))
            if found is not None:
                return found
    return None


def _same(first: Origin | None, second: Origin | None) -> Origin | None:
    return first if first is not None and first == second else None


def _column(expr: exp.Expr, ctes: dict[str, exp.Expr]) -> Origin | None:
    """The release column a plain column carries unchanged. A column written without its
    source belongs to the only source of the SELECT around it."""
    if not isinstance(expr, exp.Column):
        return None
    if expr.table:
        select = span_draft_admission._holder(expr)
        alias = expr.table.lower()
    else:
        select = expr.find_ancestor(exp.Select)
        names = list(_sources(select)) if select is not None else []
        if len(names) != 1:
            return None
        alias = names[0]
    if select is None:
        return None
    return _origin(select, alias, expr.name, ctes, 0)


def _keys(query: exp.Select) -> set[tuple[str, str]] | None:
    """The group columns of a SELECT that groups by plain columns of its one relation, as
    (source, column); None for any other SELECT."""
    group = query.args.get("group")
    if group is None or query.args.get("distinct") is not None or query.args.get("joins"):
        return None
    if any(group.args.get(extra) for extra in ("grouping_sets", "cube", "rollup", "totals", "all")):
        return None
    columns = list(group.expressions)
    if not columns or not all(isinstance(c, exp.Column) for c in columns):
        return None
    inner = [_plain(query, c) for c in columns]
    if any(c is None for c in inner):
        return None
    return {c for c in inner if c is not None}


def _grouped(query: exp.Expr | None, ctes: dict[str, exp.Expr]) -> Origin | None:
    """The release column a one-column query hands on from a grouping on that column: a group
    column of the query itself, or a group column of the one grouped step it reads. None for
    any other query."""
    while isinstance(query, (exp.Subquery, exp.Paren)):
        query = query.this
    if not isinstance(query, exp.Select) or len(query.selects) != 1:
        return None
    if query.args.get("distinct") is not None or query.args.get("joins"):
        return None
    item = query.selects[0].unalias()
    keys = _keys(query)
    if query.args.get("group") is not None:
        inner = _plain(query, item)
        if keys is None or inner is None or inner not in keys:
            return None
        return _origin(query, inner[0], inner[1], ctes, 0)
    inner = _plain(query, item)
    if inner is None:
        return None
    carried = _group_key(query, inner[0], ctes, 0)
    if carried is None or inner[1] not in carried:
        return None
    return _origin(query, inner[0], inner[1], ctes, 0)


def compared(sql: str) -> str:
    """Why a set operation of the statement compares a release column with itself, or cannot be
    traced; "" where none does."""
    try:
        (tree,) = sqlglot.parse(sql, read="trino")
    except (SqlglotError, ValueError, RecursionError):
        return _UNTRACED
    if tree is None:
        return _UNTRACED
    ctes = {cte.alias_or_name.lower(): cte.this for cte in tree.find_all(exp.CTE)}
    for node in tree.find_all(exp.Intersect, exp.Except):
        try:
            left, right = _outputs(node.this, ctes), _outputs(node.expression, ctes)
        except RecursionError:
            return _UNTRACED
        if left is None or right is None or len(left) != len(right):
            return _UNTRACED
        for first, second in zip(left, right, strict=True):
            both = sorted(first & second)
            if both:
                table, column = both[0]
                return (
                    f"a set operation that compares {table}.{column} with itself, "
                    "which no release approves as a relationship"
                )
    return ""


def finding(sql: str, release: Release) -> str:
    """What a correction step is told about a statement: "" for an admitted one, otherwise the
    refusal in words, at most `MAX_FINDING` characters."""
    why, reason = explain(sql, release)
    if why is None:
        return ""
    details: list[str] = []
    try:
        details = list(validate_drafted_sql(sql, _catalog(_checked(release))).errors)
    except (SqlglotError, ValueError, RecursionError):
        pass
    if not details and why == "join":
        details = [reason]
    text = "The statement is not admitted: " + _LABELS.get(why, why)
    if details:
        text += " (" + "; ".join(" ".join(d.split()) for d in details) + ")"
    return text[:MAX_FINDING]


def _outputs(query: exp.Expr | None, ctes: dict[str, exp.Expr]) -> list[set[Origin]] | None:
    """For each output column of a query, the release columns it can carry a value of; None
    where a column cannot be traced or the query lists none by name."""
    while isinstance(query, (exp.Subquery, exp.Paren)):
        query = query.this
    if isinstance(query, exp.SetOperation):
        left, right = _outputs(query.this, ctes), _outputs(query.expression, ctes)
        if left is None or right is None or len(left) != len(right):
            return None
        return [first | second for first, second in zip(left, right, strict=True)]
    if not isinstance(query, exp.Select) or not query.selects:
        return None
    found: list[set[Origin]] = []
    for item in query.selects:
        inner = item.unalias()
        if isinstance(inner, exp.Star) or (
            isinstance(inner, exp.Column) and isinstance(inner.this, exp.Star)
        ):
            return None
        reached = _reach(item, ctes)
        if reached is None:
            return None
        found.append(reached)
    return found
