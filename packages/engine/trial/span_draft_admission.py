"""Admission of a statement of the drafting route: the shared screen, and one further shape.

`screen` has the signature and the labels of `portable_admission.screen` and gives its verdict
for every statement but one kind. The shared screen refuses, as `join`, every equality between
two relations on the same column of the same release table: it reads it as a join of the table
with itself, which no release approves. One such equality cannot multiply or invent a row: the
match of a relation with a grouped step on the step's own group columns. A grouped step holds at
most one row per combination of its group columns, so

    in a join    the grouped step is the relation an inner or a left join adds, and the ON clause
                 is a conjunction of equalities that equates every group column of the step
                 with a column of an earlier relation: every row meets at most one row of the
                 step
    in EXISTS    one side of the equality is a group column of a grouped step: a test for a
                 row, which adds none

A grouped step is a common table expression that groups, or one that reads exactly one such
relation without a join, a set operation or DISTINCT and hands its group columns on unchanged.

The statement is admitted only when all of this holds:

    1. the shared screen says `join`;
    2. every error of the shared validator is a comparison of one column of one release table
       with itself;
    3. every equality of two columns in the statement that leads to the same column of the same
       release table has the shape above, and these columns are exactly the ones the validator
       names;
    4. no other comparison of the statement can meet one of these columns on both of its
       sides, whatever stands around the column (an expression, an aggregate, a subquery, a
       list): the validator names a column once however often it is matched, so every other
       comparison is traced here;
    5. the shared screen passes the statement once these columns count as related to
       themselves, which runs every other check of the shared screen unchanged: one statement,
       the tables and columns of the release, every other join, one numeric aggregate on the
       last line, and listed values only.

Anything else keeps the verdict of the shared screen. A statement that holds an admitted match
and fails a later check of the shared screen is refused with the label of that check. `explain`
gives the reason in words.
"""

from __future__ import annotations

import re
from typing import Any, cast

import sqlglot
from sqlglot import exp
from sqlglot.errors import SqlglotError

from ontaix_engine.analytics.scoped_draft import Release, _catalog, _checked, direct_checks
from ontaix_engine.models.catalog import Catalog, RelationshipBinding, TableRef
from ontaix_engine.validation import validate_drafted_sql
from trial import portable_admission, shape_policy

_SELF = re.compile(r"join (\S+)\.(\w+) = (\S+)\.(\w+) is not an approved relationship")
_MAX_DEPTH = 40

# A column of a release table: (table as source.schema.table, column), both in lower case.
type Origin = tuple[str, str]


class _Wide:
    """The catalog of a release in which some columns count as related to themselves."""

    def __init__(self, base: Catalog, columns: set[Origin]):
        refs = {
            f"{t.source}.{t.schema_name}.{t.table}".lower(): (c.concept, t)
            for c in base.concepts
            for t in (c.table,)
        }
        links = tuple(
            RelationshipBinding(
                name=f"same {column} of {concept}",
                from_concept=concept,
                to_concept=concept,
                from_table=ref,
                from_column=_spelled(base, ref, column),
                to_table=ref,
                to_column=_spelled(base, ref, column),
            )
            for table, column in sorted(columns)
            for concept, ref in (refs[table],)
        )
        self.metadata = base.model_copy(update={"relationships": (*base.relationships, *links)})

    def catalog(self, _: int) -> Catalog:
        return self.metadata


def screen(sql: str, release: Release) -> str | None:
    """The verdict of the shared screen, except that a match with a grouped step on its group
    columns is admitted. None admits; a label refuses."""
    return explain(sql, release)[0]


def explain(sql: str, release: Release) -> tuple[str | None, str]:
    """The verdict and why: the label of the shared screen with the reason this admission keeps
    it, or None with what was admitted."""
    why = portable_admission.screen(sql, release)
    if why is None:
        return None, "admitted by the shared screen"
    if why != "join":
        return why, f"refused by the shared screen: {why}"
    try:
        checked = _checked(release)
        base = _catalog(checked)
        errors = validate_drafted_sql(sql, base).errors
        flagged: list[Origin] = []
        for error in errors:
            found = _SELF.fullmatch(error)
            if found is None:
                return why, f"the shared validator also finds: {error}"
            if (found[1], found[2]) != (found[3], found[4]):
                return why, f"a match of two different columns: {error}"
            flagged.append((found[1].lower(), found[2].lower()))
        (tree,) = sqlglot.parse(sql, read="trino")
        if tree is None:
            return why, "the statement is not read"
        matches, reason = _matches(tree)
        if reason:
            return why, reason
        if set(matches) != set(flagged):
            return why, "a comparison of a column with itself that is not a plain equality of two columns"
        wide = _Wide(base, set(matches))
        inner = shape_policy.screen(sql, 0, requests=cast(Any, wide))
        if inner == "scope_or_binding":
            return why, "the statement does not bind once the matches count as approved"
        if inner:
            return inner, f"refused by the shared screen: {inner}"
        if not direct_checks(sql, checked):
            return "closed_value", "refused by the shared screen: closed_value"
    except (SqlglotError, ValueError, KeyError, RecursionError):
        return why, "the statement is not read"
    return None, f"admitted: {len(matches)} match(es) with a grouped step on its group columns"


def _spelled(catalog: Catalog, ref: TableRef, column: str) -> str:
    """The column as the catalog spells it."""
    return next(name for name in catalog.columns_of(ref) if name.lower() == column)


_COMPARISONS = (
    exp.EQ,
    exp.NEQ,
    exp.NullSafeEQ,
    exp.NullSafeNEQ,
    exp.LT,
    exp.LTE,
    exp.GT,
    exp.GTE,
    exp.In,
    exp.Between,
    exp.Case,
    exp.Nullif,
    exp.ArrayContains,
    exp.ArrayPosition,
)


def _matches(tree: exp.Expr) -> tuple[list[Origin], str]:
    """The release column behind every equality of two columns that leads to one column of one
    release table, and "" when each has the admitted shape and no other comparison can meet
    such a column on both sides; otherwise why not."""
    if any(isinstance(node, (exp.Intersect, exp.Except)) for node in tree.walk()):
        return [], "a set operation that compares rows"
    if any(join.args.get("using") or join.method for join in tree.find_all(exp.Join)):
        return [], "a join without a plain ON"
    ctes = {cte.alias_or_name.lower(): cte.this for cte in tree.find_all(exp.CTE)}
    found: list[Origin] = []
    others: list[exp.Expr] = []
    for node in tree.find_all(*_COMPARISONS):
        origin, reason = _admitted(node, ctes)
        if reason:
            return [], reason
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


def _admitted(node: exp.Expr, ctes: dict[str, exp.Expr]) -> tuple[Origin | None, str]:
    """For an equality of two columns that lead to one column of one release table: that
    column and "" when it has the admitted shape, or why it has not. (None, "") for any other
    comparison."""
    if not isinstance(node, exp.EQ):
        return None, ""
    left, right = node.this, node.expression
    if not isinstance(left, exp.Column) or not isinstance(right, exp.Column):
        return None, ""
    sides = [(_holder(col), col) for col in (left, right)]
    if any(select is None or not col.table for select, col in sides):
        return None, ""
    origins = [_origin(cast(exp.Select, s), c.table, c.name, ctes, 0) for s, c in sides]
    if origins[0] is None or origins[0] != origins[1]:
        return None, ""
    column = origins[0][1]
    if left.table.lower() == right.table.lower() and sides[0][0] is sides[1][0]:
        return None, "a comparison of a column with itself inside one relation"
    keys = [_group_key(cast(exp.Select, s), c.table, ctes, 0) for s, c in sides]
    grouped = [key is not None and col.name.lower() in key for key, (_, col) in zip(keys, sides, strict=True)]
    if not any(grouped):
        return None, f"a match on {column} where neither side is a group column of a grouped step"
    place = _place(node)
    if place == "exists":
        return origins[0], ""
    if not isinstance(place, exp.Join):
        return None, f"a match on {column} outside the ON of a join and outside EXISTS"
    if place.side not in ("", "LEFT") or place.kind not in ("", "INNER", "OUTER"):
        return None, "a join that is neither an inner nor a left join"
    equated = _equated(place)
    if equated is None:
        return None, "the ON of a join is not a conjunction of equalities of two columns"
    joined = place.this.alias_or_name.lower()
    whole = any(
        is_grouped and key is not None and col.table.lower() == joined and key <= equated.get(joined, set())
        for is_grouped, key, (_, col) in zip(grouped, keys, sides, strict=True)
    )
    if not whole:
        return None, (
            f"a join on {column} whose joined side is not a grouped step matched on every one of its "
            "group columns"
        )
    return origins[0], ""


def _operands(node: exp.Expr) -> tuple[exp.Expr, list[exp.Expr]]:
    """The value a comparison tests and what it is tested against."""
    if isinstance(node, exp.In):
        query = node.args.get("query")
        return node.this, [query] if query is not None else list(node.expressions)
    if isinstance(node, exp.Between):
        return node.this, [node.args["low"], node.args["high"]]
    if isinstance(node, exp.Case):
        if node.this is None:
            return node, []
        return node.this, [branch.this for branch in node.args.get("ifs") or ()]
    return node.this, [node.expression]


def _reach(expr: exp.Expr, ctes: dict[str, exp.Expr]) -> set[Origin] | None:
    """Every release column an expression can carry a value of, through any expression,
    aggregate or subquery; None where a column cannot be traced."""
    found: set[Origin] = set()
    seen: set[tuple[int, str, str]] = set()
    for col in expr.find_all(exp.Column):
        inner = _reach_column(col, ctes, seen, 0)
        if inner is None:
            return None
        found |= inner
    return found


def _reach_column(
    col: exp.Column, ctes: dict[str, exp.Expr], seen: set[tuple[int, str, str]], depth: int
) -> set[Origin] | None:
    if depth > _MAX_DEPTH:
        return None
    if col.table:
        select = _holder(col)
        alias = col.table.lower()
    else:
        select = col.find_ancestor(exp.Select)
        names = list(_sources(select)) if select is not None else []
        if len(names) != 1:
            return None
        alias = names[0]
    if select is None:
        return None
    relation = _relation(select, alias, ctes)
    if isinstance(relation, exp.Table):
        return {
            (".".join(p.lower() for p in (relation.catalog, relation.db, relation.name)), col.name.lower())
        }
    if relation is None:
        return None
    mark = (id(relation), alias, col.name.lower())
    if mark in seen:
        return set()
    seen.add(mark)
    selects = [relation] if isinstance(relation, exp.Select) else list(relation.find_all(exp.Select))
    found: set[Origin] = set()
    for inner in selects:
        if isinstance(relation, exp.Select):
            items = [item for item in inner.selects if item.alias_or_name.lower() == col.name.lower()]
        else:
            items = list(inner.selects)
        for item in items:
            for part in item.find_all(exp.Column):
                reached = _reach_column(part, ctes, seen, depth + 1)
                if reached is None:
                    return None
                found |= reached
    return found


def _holder(col: exp.Column) -> exp.Select | None:
    """The nearest SELECT around a column that has the column's relation among its sources."""
    name = col.table.lower()
    node = col.parent
    while node is not None:
        if isinstance(node, exp.Select) and name in _sources(node):
            return node
        node = node.parent
    return None


def _sources(select: exp.Select) -> dict[str, exp.Expr]:
    """The relations a SELECT reads, by the name its columns use for them."""
    found: dict[str, exp.Expr] = {}
    start = select.args.get("from_")
    items = [start.this] if start is not None else []
    items += [join.this for join in select.args.get("joins") or ()]
    for item in items:
        found[item.alias_or_name.lower()] = item
    return found


def _relation(select: exp.Select, alias: str, ctes: dict[str, exp.Expr]) -> exp.Expr | None:
    """What stands behind a source of a SELECT: a release table, or the query of a common table
    expression or of a subquery."""
    source = _sources(select).get(alias.lower())
    if isinstance(source, exp.Subquery):
        return source.this
    if isinstance(source, exp.Table):
        if not source.db and not source.catalog and source.name.lower() in ctes:
            return ctes[source.name.lower()]
        return source
    return None


def _origin(
    select: exp.Select, alias: str, column: str, ctes: dict[str, exp.Expr], depth: int
) -> Origin | None:
    """The release table and column a column of a source carries unchanged; None for a value
    that is computed, aggregated, written or taken from a set operation."""
    if depth > _MAX_DEPTH:
        return None
    relation = _relation(select, alias, ctes)
    if isinstance(relation, exp.Table):
        return ".".join(p.lower() for p in (relation.catalog, relation.db, relation.name)), column.lower()
    if not isinstance(relation, exp.Select):
        return None
    inner = _projected(relation, column)
    if inner is None:
        return None
    return _origin(relation, inner[0], inner[1], ctes, depth + 1)


def _projected(select: exp.Select, column: str) -> tuple[str, str] | None:
    """The source and the column a SELECT hands on unchanged under a name; None where that is
    not exactly one plain column of one of its sources."""
    named = [item for item in select.selects if item.alias_or_name.lower() == column.lower()]
    if len(named) != 1:
        return None
    return _plain(select, named[0])


def _plain(select: exp.Select, item: exp.Expr) -> tuple[str, str] | None:
    """The source and the name of a projection that is one plain column. A column written
    without its source belongs to the only source of the SELECT."""
    inner = item.unalias()
    if not isinstance(inner, exp.Column):
        return None
    if inner.table:
        return inner.table.lower(), inner.name.lower()
    sources = _sources(select)
    return (next(iter(sources)), inner.name.lower()) if len(sources) == 1 else None


def _group_key(select: exp.Select, alias: str, ctes: dict[str, exp.Expr], depth: int) -> set[str] | None:
    """The names under which a source of a SELECT carries the group columns of a grouped step,
    when the source is one and carries all of them; None otherwise."""
    relation = _relation(select, alias, ctes)
    if depth > _MAX_DEPTH or not isinstance(relation, exp.Select):
        return None
    return _key_of(relation, ctes, depth)


def _key_of(relation: exp.Select, ctes: dict[str, exp.Expr], depth: int) -> set[str] | None:
    if relation.args.get("distinct") is not None or relation.args.get("joins"):
        return None
    group = relation.args.get("group")
    if group is not None:
        if any(group.args.get(extra) for extra in ("grouping_sets", "cube", "rollup", "totals", "all")):
            return None
        columns = list(group.expressions)
        if not columns or not all(isinstance(c, exp.Column) for c in columns):
            return None
        inner = [_plain(relation, c) for c in columns]
        if any(c is None for c in inner):
            return None
        return _handed_on(relation, {c for c in inner if c is not None})
    sources = _sources(relation)
    if len(sources) != 1:
        return None
    (alias,) = sources
    inner = _group_key(relation, alias, ctes, depth + 1)
    if inner is None:
        return None
    return _handed_on(relation, {(alias, name) for name in inner})


def _handed_on(select: exp.Select, columns: set[tuple[str, str]]) -> set[str] | None:
    """The output names of some columns of the sources of a SELECT, when each is handed on as a
    plain column."""
    plain = [(item.alias_or_name.lower(), _plain(select, item)) for item in select.selects]
    names: set[str] = set()
    for column in columns:
        outputs = [name for name, inner in plain if inner == column]
        if not outputs:
            return None
        names.add(outputs[0])
    return names


def _place(eq: exp.EQ) -> exp.Join | str | None:
    """Where an equality stands: the join whose ON holds it, "exists" for the WHERE of the
    query of an EXISTS test, None for anywhere else."""
    node: exp.Expr | None = eq.parent
    while isinstance(node, (exp.And, exp.Paren)):
        node = node.parent
    if isinstance(node, exp.Join) and _within(eq, node.args.get("on")):
        return node
    if isinstance(node, exp.Where) and isinstance(node.parent, exp.Select):
        if isinstance(node.parent.parent, exp.Exists):
            return "exists"
    return None


def _within(node: exp.Expr, root: exp.Expr | None) -> bool:
    current: exp.Expr | None = node
    while current is not None:
        if current is root:
            return True
        current = current.parent
    return False


def _equated(join: exp.Join) -> dict[str, set[str]] | None:
    """The columns of each relation that the ON of a join equates with a column of another
    relation; None where the ON is not a conjunction of such equalities."""
    on = join.args.get("on")
    if on is None:
        return None
    found: dict[str, set[str]] = {}
    for term in on.unnest().flatten() if isinstance(on.unnest(), exp.And) else [on.unnest()]:
        term = term.unnest()
        if not isinstance(term, exp.EQ):
            return None
        left, right = term.this, term.expression
        if not isinstance(left, exp.Column) or not isinstance(right, exp.Column):
            return None
        if not left.table or not right.table or left.table.lower() == right.table.lower():
            return None
        found.setdefault(left.table.lower(), set()).add(left.name.lower())
        found.setdefault(right.table.lower(), set()).add(right.name.lower())
    return found
