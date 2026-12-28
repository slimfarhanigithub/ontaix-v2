"""Admission of a statement in the hosted comparison, for all five configurations.

`screen` has the signature and the labels of `span_draft_admission.screen` and gives its verdict
for every statement but one kind. That screen refuses, as `join`, a comparison of a column of a
release table with the same column of the same table when it is written as a join or as an IN
test. It admits the same comparison written as a set operation:

    SELECT k FROM t WHERE a  INTERSECT  SELECT k FROM t WHERE b
    SELECT k FROM t WHERE a  EXCEPT     SELECT k FROM t WHERE b

INTERSECT keeps a row of one side that equals a row of the other, and EXCEPT one that equals
none: both compare the rows of the two sides column by column, as a join on those columns does.
Here a statement is refused, as `join`, when an INTERSECT or an EXCEPT, with or without ALL,
pairs two columns that can carry a value of the same column of the same release table, through
any expression, subquery or common table expression. A set operation whose columns cannot be
traced to release columns is refused too. UNION compares nothing and is left alone, and so is a
set operation between columns of two different tables, which the shared validator checks
against the approved relationships.

`finding` words a refusal for a correction step: the label, and what the shared validator names.
It holds names of the authorised schema only, never a row and never a figure.
"""

from __future__ import annotations

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from ontaix_engine.analytics.scoped_draft import Release, _catalog, _checked
from ontaix_engine.validation import validate_drafted_sql
from trial import span_draft_admission
from trial.span_draft_admission import Origin, _reach

MAX_FINDING = 500
_UNTRACED = "a set operation that compares rows whose columns cannot be traced to the release"
_LABELS = {
    "parse": "the statement is not read as one Trino SELECT",
    "wildcard": "list explicit columns instead of a wildcard",
    "join": "a join or a comparison between tables that is not an approved relationship",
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
    """The verdict and why: the label and reason of `span_draft_admission.explain`, or `join`
    with the set operation that compares a column with itself."""
    why, reason = span_draft_admission.explain(sql, release)
    if why is not None:
        return why, reason
    found = compared(sql)
    if found:
        return "join", found
    return None, reason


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
