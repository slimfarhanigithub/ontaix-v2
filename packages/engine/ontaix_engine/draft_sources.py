"""Identify physical fields in a qualified draft without sharing aliases across query blocks."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass, replace
from typing import Literal

from sqlglot import exp
from sqlglot.errors import OptimizeError
from sqlglot.optimizer.resolver import Resolver
from sqlglot.optimizer.scope import Scope, traverse_scope
from sqlglot.schema import Schema

from ontaix_engine.key_types import ColumnKey, bigint_casts, integer_keys, text_joins
from ontaix_engine.models.catalog import Catalog, TableRef

PRESERVE_REFERENCE = "preserve the text reference and CAST the integer key AS VARCHAR"

type TableIndex = dict[tuple[str, str, str], TableRef]


def logical_tables(tree: exp.Expr) -> set[int]:
    """Only references resolved to a local CTE are exempt from physical table lookup."""
    if not tree.find(exp.CTE):
        return set()
    return {
        id(node)
        for scope in traverse_scope(tree)
        for node, source in scope.selected_sources.values()
        if isinstance(node, exp.Table) and isinstance(source, Scope)
    }


def has_source_wildcard(tree: exp.Expr) -> bool:
    """Check the submitted SQL before qualification expands stars using only the visible catalog."""
    if all(isinstance(s.parent, exp.Count) and s.parent.this is s for s in tree.find_all(exp.Star)):
        return False
    for scope in traverse_scope(tree):
        for star in scope.find_all(exp.Star):
            parent = star.parent
            if isinstance(parent, exp.Count) and parent.this is star:
                continue
            if isinstance(parent, exp.Column) and parent.table:
                source = scope.selected_sources.get(parent.table)
                if source and isinstance(source[1], Scope):
                    continue
            elif isinstance(parent, exp.Select) and scope.selected_sources:
                if all(isinstance(s, Scope) for _, s in scope.selected_sources.values()):
                    continue
            return True
    return False


def _projections(scope: Scope) -> list[exp.Expr]:
    if not isinstance(scope.expression, exp.Selectable):
        raise OptimizeError("expected a selectable source")
    return scope.expression.selects


@dataclass(frozen=True)
class _Field:
    key: ColumnKey
    relation: int
    form: Literal["raw", "text", "bigint", "changed"] = "raw"
    direct: bool = True


type Fields = frozenset[_Field]


# These expressions can return a value of their input, unlike a count or a rank.
_KEY_VALUES = (
    exp.Min,
    exp.Max,
    exp.ArrayAgg,
    exp.ArgMin,
    exp.ArgMax,
    exp.AnyValue,
    exp.FirstValue,
    exp.LastValue,
    exp.NthValue,
    exp.Lead,
    exp.Lag,
)
_WRAPPERS = (
    exp.Window,
    exp.Filter,
    exp.IgnoreNulls,
    exp.RespectNulls,
    exp.Any,
    exp.All,
    exp.Bracket,
    exp.ArrayMin,
    exp.ArrayMax,
)


def _pairs(first: Fields, second: Fields) -> Iterator[tuple[_Field, _Field]]:
    for a in first:
        for b in second:
            if a.relation != b.relation or a.key[0] != b.key[0]:
                yield a, b


class DraftSources:
    """Trace projected fields once per query. Scope and expression identities are local to the tree."""

    def __init__(
        self, tree: exp.Expr, allowed: TableIndex, visible: dict[TableRef, set[str]], schema: Schema
    ) -> None:
        self.integers: set[ColumnKey] = set()
        self.keys: set[ColumnKey] = set()
        self.visible = visible
        self.schema = schema
        self.scopes = list(traverse_scope(tree))
        self.queries = {id(s.expression): s for s in self.scopes}
        self.tables: dict[int, TableRef] = {}
        self.columns: set[str] = set()
        self.outputs: dict[tuple[Scope, int], Fields] = {}
        self.active: set[tuple[Scope, int]] = set()
        for table in tree.find_all(exp.Table):
            key = (table.catalog.lower(), table.db.lower(), table.name.lower())
            if key in allowed:
                self.tables[id(table)] = allowed[key]

    def _output(self, scope: Scope, position: int) -> Fields:
        index = (scope, position)
        if index in self.outputs:
            return self.outputs[index]
        if index in self.active:
            raise OptimizeError("recursive projection cannot be resolved")
        self.active.add(index)
        projections = _projections(scope)
        if position >= len(projections):
            raise OptimizeError("missing projected column")
        if scope.set_operation_scopes:
            # UNION names come from the first SELECT. Values come from every branch by position.
            branches = [self._output(child, position) for child in scope.set_operation_scopes]
            result = frozenset(field for branch in branches for field in branch)
            if not all(branches):
                # A literal or aggregate contributes no fields. Preserve that missing link.
                result = frozenset(replace(field, direct=False) for field in result)
        else:
            result = self._fields(scope, projections[position].unalias())
        self.active.remove(index)
        self.outputs[index] = result
        return result

    def _column(self, scope: Scope, col: exp.Column) -> Fields:
        current: Scope | None = scope
        while current is not None:
            match = current.selected_sources.get(col.table)
            if match:
                node, source = match
                if isinstance(source, exp.Table):
                    ref = self.tables.get(id(source))
                    if ref is None:
                        raise OptimizeError("unresolved physical source")
                    if col.name.lower() not in self.visible[ref]:
                        raise OptimizeError("column outside the catalog")
                    self.columns.add(f"{ref.qualified}.{col.name}")
                    return frozenset({_Field((ref, col.name.lower()), id(node))})
                matches = [
                    i
                    for i, item in enumerate(_projections(source))
                    if item.alias_or_name.lower() == col.name.lower()
                ]
                if len(matches) != 1:
                    raise OptimizeError("unresolved or ambiguous projected column")
                return frozenset(
                    replace(field, relation=id(node)) for field in self._output(source, matches[0])
                )
            if not current.can_be_correlated:
                break
            current = current.parent
        # ORDER BY can keep a bare output name after qualification. Do not treat
        # an unresolved input to HAVING or a window as a reference to an output.
        ordered = col.find_ancestor(exp.Ordered)
        if (
            not col.table
            and isinstance(ordered, exp.Ordered)
            and ordered.this.unnest() is col
            and ordered.parent is scope.expression.args.get("order")
            and sum(p.alias_or_name.lower() == col.name.lower() for p in _projections(scope)) == 1
        ):
            return frozenset()
        raise OptimizeError("unresolved column outside the catalog")

    def _fields(self, scope: Scope, expr: exp.Expr) -> Fields:
        operand = expr.unnest()
        if isinstance(operand, exp.Column):
            return self._column(scope, operand)
        if isinstance(operand, exp.Query):
            nested = self.queries.get(id(operand))
            if not nested or len(_projections(nested)) != 1:
                raise OptimizeError("expected one projected column for a key comparison")
            # A scalar lookup can be checked for type compatibility but cannot link two rows.
            return frozenset(replace(field, direct=False) for field in self._output(nested, 0))
        if isinstance(operand, _WRAPPERS):
            # A partition, ordering or filter affects which key is returned, not its spelling.
            return frozenset(replace(f, direct=False) for f in self._fields(scope, operand.this))
        if isinstance(operand, exp.Array):
            return frozenset(
                replace(f, direct=False)
                for element in operand.expressions
                for f in self._fields(scope, element)
            )
        if isinstance(operand, _KEY_VALUES):
            value = operand.this
            if isinstance(value, exp.Order):
                value = value.this
            inputs = value.expressions if isinstance(value, exp.Distinct) else [value]
            if (default := operand.args.get("default")) is not None:
                inputs = [*inputs, default]
            # Keep key lineage, while comparisons of independent date or amount
            # aggregates still operate on measures rather than row identifiers.
            return frozenset(
                replace(f, direct=False)
                for item in inputs
                for f in self._fields(scope, item)
                if f.key in self.keys
            )
        if isinstance(operand, exp.AggFunc):
            return frozenset()
        if isinstance(operand, exp.Cast):
            target = operand.args.get("to")
            if (
                isinstance(target, exp.DataType)
                and target.this in (exp.DataType.Type.VARCHAR, exp.DataType.Type.BIGINT)
                and not target.expressions
            ):
                # Untyped historical releases also contain direct conversions to BIGINT.
                form: Literal["text", "bigint"] = (
                    "text" if target.this == exp.DataType.Type.VARCHAR else "bigint"
                )
                result: set[_Field] = set()
                for field in self._fields(scope, operand.this):
                    unchanged = (
                        field.form == "raw"
                        or field.form == form == "text"
                        or (field.form == "bigint" and field.key in self.integers)
                    )
                    result.add(replace(field, form=form if unchanged else "changed"))
                return frozenset(result)

        # A surrounding transformation loses the guarantee even on a grouped key.
        # Avoid pulling in columns used only to order, partition or filter a value.
        boundaries = (exp.Column, exp.Query, exp.AggFunc, *_WRAPPERS)
        return frozenset(
            replace(field, form="changed")
            for c in operand.walk(prune=lambda n: isinstance(n, boundaries))
            if isinstance(c, boundaries) and (not isinstance(c, exp.Query) or isinstance(c, exp.Subquery))
            for field in self._fields(scope, c)
        )

    def _comparisons(
        self, scope: Scope, mixed: set[tuple[ColumnKey, ColumnKey]]
    ) -> Iterator[tuple[_Field, _Field]]:
        if isinstance(scope.expression, (exp.Intersect, exp.Except)):
            # Set membership compares corresponding positions, regardless of their aliases.
            # UNION combines rows without requiring a match in the other input.
            left_branch, right_branch = scope.set_operation_scopes
            if len(_projections(left_branch)) != len(_projections(right_branch)):
                raise OptimizeError("set inputs need matching column counts")
            for i in range(len(_projections(left_branch))):
                for a, b in _pairs(self._output(left_branch, i), self._output(right_branch, i)):
                    if a.key != b.key:
                        yield a, b

        equality = (
            exp.EQ,
            exp.NullSafeEQ,
            exp.In,
            exp.Case,
            exp.Nullif,
            exp.ArrayContains,
            exp.ArrayPosition,
        )
        filters = (exp.NEQ, exp.NullSafeNEQ, exp.LT, exp.LTE, exp.GT, exp.GTE, exp.Between)
        for comparison in scope.find_all(*equality, *filters):
            if isinstance(comparison, exp.In):
                query = comparison.args.get("query")
                operands = [query] if query is not None else comparison.expressions
            elif isinstance(comparison, exp.Case):
                if comparison.this is None:
                    # Searched CASE has explicit predicates, handled individually.
                    continue
                operands = [branch.this for branch in comparison.args["ifs"]]
            elif isinstance(comparison, exp.Between):
                operands = [comparison.args["low"], comparison.args["high"]]
            else:
                operands = [comparison.expression]
            first = self._fields(scope, comparison.this)
            for right in operands:
                for a, b in _pairs(first, self._fields(scope, right)):
                    # Negation and paired bounds can also test membership. Independent
                    # filters (e.g. delivery date > promised date) need no relationship.
                    if isinstance(comparison, equality) or (a.key, b.key) in mixed or (b.key, a.key) in mixed:
                        yield a, b

    def _requires_link(self, scope: Scope, predicate: exp.Expr, left: set[int], right: set[int]) -> bool:
        """A key comparison must hold for every match. Check its release binding in _comparisons."""
        term = predicate.unnest()
        if isinstance(term, (exp.And, exp.Or)):
            # An AND needs one mandatory link. In an OR every alternative needs one.
            combine = any if isinstance(term, exp.And) else all
            return combine(self._requires_link(scope, p, left, right) for p in term.flatten())

        if isinstance(term, exp.EQ):
            other = [term.right]
        elif isinstance(term, exp.In) and term.expressions and not term.args.get("query"):
            other = term.expressions
        else:
            # IS NOT DISTINCT FROM can match two missing keys.
            return False

        def side(expr: exp.Expr) -> set[int] | None:
            fields = self._fields(scope, expr)
            if not fields or any(not f.direct or f.form == "changed" for f in fields):
                return None
            if all(f.relation in left for f in fields):
                return left
            if all(f.relation in right for f in fields):
                return right
            return None

        first = side(term.this)
        if first is None:
            return False
        opposite = right if first is left else left
        return all(side(p) is opposite for p in other)

    def _join_errors(self, scope: Scope) -> list[str]:
        """Resolve the two inputs at each join, including parenthesized groups of joins."""
        remaining = {id(j) for j in scope.find_all(exp.Join)}
        if not remaining:
            return []
        errors: list[str] = []

        def sources(node: exp.Expr) -> set[int]:
            if isinstance(node, exp.Subquery) and not isinstance(node.this, exp.Query):
                return connect(node, sources(node.this))
            match = scope.selected_sources.get(node.alias_or_name)
            if not match:
                raise OptimizeError("unresolved join input")
            return connect(node, {id(match[0])})

        def connect(node: exp.Expr, left: set[int]) -> set[int]:
            for join in node.args.get("joins") or ():
                remaining.discard(id(join))
                right = sources(join.this)
                on = join.args.get("on")
                if on is None:
                    errors.append("join has no condition")
                elif not self._requires_link(scope, on, left, right):
                    errors.append("each join needs an approved relationship between its two sides")
                left.update(right)
            return left

        start = scope.expression.args.get("from_")
        if start is not None:
            connect(scope.expression, sources(start.this))
        if remaining:
            errors.append("cannot establish the approved relationship for this join")
        return errors

    def check(self, catalog: Catalog) -> list[str]:
        approved = {
            frozenset({(r.from_table, r.from_column.lower()), (r.to_table, r.to_column.lower())})
            for r in catalog.relationships
        }
        self.keys = {key for pair in approved for key in pair}
        self.keys.update((c.table, name.lower()) for c in catalog.concepts for name in c.key)
        self.integers = integer_keys(catalog)
        mixed = text_joins(catalog)
        widening = bigint_casts(catalog)
        errors: list[str] = []
        for scope in self.scopes:
            # Trino resolves GROUP BY and HAVING against inputs, even when an
            # output has the same name. With alias expansion disabled, SQLGlot
            # can leave an unqualified HAVING input for us to resolve.
            having = scope.expression.args.get("having")
            resolver = Resolver(scope, self.schema) if having is not None else None
            for column in scope.find_all(exp.Column):
                if resolver and not column.table and column.find_ancestor(exp.Having) is having:
                    column.set("table", resolver.get_table(column))
                self._column(scope, column)
            errors.extend(self._join_errors(scope))
            for a, b in self._comparisons(scope, mixed):
                if frozenset((a.key, b.key)) not in approved:
                    errors.append(
                        f"join {a.key[0].qualified}.{a.key[1]} = {b.key[0].qualified}.{b.key[1]} "
                        "is not an approved relationship"
                    )
                    continue
                if (b.key, a.key) in mixed:
                    a, b = b, a
                if (a.key, b.key) in mixed and (a.form not in ("raw", "text") or b.form != "text"):
                    errors.append(PRESERVE_REFERENCE)
                elif (a.form == "bigint" and (a.key, b.key) not in widening) or (
                    b.form == "bigint" and (b.key, a.key) not in widening
                ):
                    errors.append("use BIGINT only to widen an integer key")
        return list(dict.fromkeys(errors))
