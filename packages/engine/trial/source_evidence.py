"""Identify the catalogs feeding one T-001 result, separately from the release inventory."""

from __future__ import annotations

from decimal import Decimal

from sqlglot import exp
from sqlglot.errors import OptimizeError
from sqlglot.optimizer.scope import Scope, traverse_scope
from sqlglot.optimizer.simplify import simplify

type Sources = frozenset[str]
_EMPTY: Sources = frozenset()


def contributing_sources(query: exp.Query) -> Sources:
    """Follow a single result backwards. Never submit the analysis tree to a database."""
    try:
        # Discard predicates such as TRUE OR EXISTS (...) before following subqueries.
        tree = query.copy()
        for term in tree.find_all(exp.And, exp.Or):
            # EXISTS is two-valued, unlike predicates on nullable columns.
            for a, b in ((term.left, term.right), (term.right, term.left)):
                if isinstance(a, exp.Exists) and isinstance(b, exp.Not) and a == b.this:
                    term.replace(exp.Boolean(this=isinstance(term, exp.Or)))
                    break
        tree = simplify(tree, coalesce_simplification=True, dialect="trino")
        graph = _Evidence(tree)
        root = graph.scopes.get(id(tree.unnest()))
        if root is None or len(_columns(root)) != 1:
            return _EMPTY
        return graph.trace(root, 0)
    except (OptimizeError, RecursionError, ArithmeticError, TypeError, ValueError):
        return _EMPTY


def _columns(scope: Scope) -> list[exp.Expr]:
    if not isinstance(scope.expression, exp.Selectable):
        raise OptimizeError("expected a selectable source")
    return scope.expression.selects


def _scalar_aggregate(scope: Scope) -> bool:
    # Without grouping, an aggregate produces one row even on empty input.
    # A window function, by contrast, retains the input rows.
    return not scope.expression.args.get("group") and any(
        not fn.find_ancestor(exp.Window) for fn in scope.find_all(exp.AggFunc)
    )


def _zero(node: exp.Expr | None) -> bool:
    if isinstance(node, exp.Neg):
        node = node.this
    return isinstance(node, exp.Literal) and node.is_number and Decimal(node.this) == 0


def _false(clause: exp.Expr | None) -> bool:
    return clause is not None and (
        isinstance(clause.this, exp.Null) or isinstance(clause.this, exp.Boolean) and not clause.this.this
    )


def _inactive(scope: Scope) -> bool:
    # Even where a scalar aggregate still emits one row, a false input
    # predicate prevents the table's data from contributing to its value.
    args = scope.expression.args
    limit = args.get("limit")
    return (
        (limit is not None and _zero(limit.expression))
        or _false(args.get("where"))
        or _false(args.get("having"))
    )


def _always_has_row(scope: Scope) -> bool:
    """The projection in EXISTS does not matter, only whether a row can be absent."""
    args = scope.expression.args
    if args.get("offset") or args.get("having") or args.get("qualify"):
        return False
    limit = args.get("limit")
    if limit is not None and _zero(limit.expression):
        return False
    if isinstance(scope.expression, exp.Union):
        return any(_always_has_row(branch) for branch in scope.set_operation_scopes)
    return isinstance(scope.expression, exp.Select) and (
        _scalar_aggregate(scope) or not args.get("from_") and not args.get("where")
    )


def _simple_case(node: exp.Case) -> list[exp.Expr]:
    """Discard unreachable arms of a searched CASE after predicate simplification."""
    active: list[exp.Expr] = []
    for branch in node.args["ifs"]:
        if _false(branch):
            continue
        if isinstance(branch.this, exp.Boolean):
            return [*active, branch.args["true"]]
        active.append(branch)
    return [*active, node.args.get("default") or exp.Null()]


class _Evidence:
    def __init__(self, tree: exp.Expr) -> None:
        self.scopes = {id(s.expression): s for s in traverse_scope(tree)}
        self.results: dict[tuple[Scope, int | None], Sources] = {}
        self.active: set[tuple[Scope, int | None]] = set()

    def trace(self, scope: Scope, position: int | None) -> Sources:
        """None traces the number of rows. An index traces the value in that output column."""
        key = (scope, position)
        if key in self.results:
            return self.results[key]
        if key in self.active:
            raise OptimizeError("recursive source evidence")
        self.active.add(key)
        if _inactive(scope):
            result = _EMPTY
        elif scope.set_operation_scopes:
            result = _EMPTY.union(*(self.trace(s, position) for s in scope.set_operation_scopes))
        elif position is None:
            result = self._rows(scope)
        else:
            columns = _columns(scope)
            if position >= len(columns):
                raise OptimizeError("missing output column")
            result = self._value(scope, columns[position].unalias())
        self.active.remove(key)
        self.results[key] = result
        return result

    def _rows(self, scope: Scope) -> Sources:
        having = scope.expression.args.get("having")
        result = self._value(scope, having) if having is not None else _EMPTY
        if _scalar_aggregate(scope):
            return result
        if scope.expression.args.get("distinct"):
            result |= _EMPTY.union(*(self.trace(scope, i) for i in range(len(_columns(scope)))))
        return result | self._inputs(scope)

    def _inputs(self, scope: Scope) -> Sources:
        # Existence and COUNT(*) observe rows, not every projected value.
        # An unused nullable side of an outer join is insufficient evidence.
        aliases = list(scope.selected_sources)
        for join in scope.find_all(exp.Join):
            if join.side == "LEFT":
                aliases.remove(join.this.alias_or_name)
            elif join.side == "RIGHT":
                aliases = aliases[aliases.index(join.this.alias_or_name) :]
            elif join.side == "FULL":
                # No side is mandatory. Explicit predicates and fields can
                # still demonstrate a contribution from either input.
                aliases = []
        result = _EMPTY
        for alias in aliases:
            _, source = scope.selected_sources[alias]
            if isinstance(source, exp.Table):
                result |= frozenset({source.catalog})
            else:
                result |= self.trace(source, None)
        for clause in ("where", "group"):
            predicate = scope.expression.args.get(clause)
            if predicate is not None:
                result |= self._value(scope, predicate)
        return result

    def _field(self, scope: Scope, column: exp.Column) -> Sources:
        current: Scope | None = scope
        while current is not None:
            entry = current.selected_sources.get(column.table)
            if entry:
                _, source = entry
                if isinstance(source, exp.Table):
                    return frozenset({source.catalog})
                indices = [
                    i
                    for i, c in enumerate(_columns(source))
                    if c.alias_or_name.lower() == column.name.lower()
                ]
                if len(indices) != 1:
                    raise OptimizeError("ambiguous projected input")
                return self.trace(source, indices[0])
            current = current.parent if current.can_be_correlated else None
        raise OptimizeError("unresolved column")

    def _count(self, expr: exp.Expr) -> bool:
        node = expr.unnest()
        if isinstance(node, exp.Query):
            nested = self._nested(node)
            if not _always_has_row(nested) or not isinstance(nested.expression, exp.Select):
                return False
            node = _columns(nested)[0].unalias().unnest()
        return isinstance(node, exp.Count)

    def _non_null(self, expr: exp.Expr) -> bool:
        node = expr.unnest()
        if isinstance(node, (exp.Literal, exp.Boolean)) or self._count(node):
            return True
        if isinstance(node, exp.Coalesce):
            return any(self._non_null(arg) for arg in node.iter_expressions())
        if isinstance(node, exp.Case) and node.this is None:
            *branches, default = _simple_case(node)
            return self._non_null(default) and all(self._non_null(b.args["true"]) for b in branches)
        return False

    def _aggregate(self, scope: Scope, node: exp.AggFunc) -> Sources:
        argument = node.this
        if isinstance(node, exp.Count):
            if isinstance(argument, exp.Distinct):
                if all(isinstance(item, (exp.Null, exp.Literal)) for item in argument.expressions):
                    return _EMPTY
            else:
                if isinstance(argument, exp.Case) and argument.this is None:
                    *branches, default = _simple_case(argument)
                    if not branches:
                        argument = default
                if isinstance(argument, exp.Null):
                    return _EMPTY
                # COUNT measures nullability, not the value of its argument.
                if isinstance(argument, exp.Star) or self._non_null(argument):
                    return self._inputs(scope)
        values = self._children(scope, node)
        if (
            values
            or isinstance(node, exp.Count)
            or (isinstance(node, exp.Sum) and argument.is_number and not _zero(argument))
        ):
            return values | self._inputs(scope)
        return _EMPTY

    def _children(self, scope: Scope, node: exp.Expr) -> Sources:
        return _EMPTY.union(*(self._value(scope, child) for child in node.iter_expressions()))

    def _value(self, scope: Scope, expr: exp.Expr) -> Sources:
        node = expr.unnest()
        if isinstance(node, exp.Column):
            return self._field(scope, node)
        if isinstance(node, exp.Exists):
            inner = self._nested(node.this)
            return _EMPTY if _always_has_row(inner) else self.trace(inner, None)
        if isinstance(node, exp.In) and node.args.get("query") is not None:
            # Even IN (SELECT 1 FROM ...) depends on the presence of input rows.
            inner = self._nested(node.args["query"])
            return self._value(scope, node.this) | self.trace(inner, None) | self.trace(inner, 0)
        if isinstance(node, exp.Query):
            return self.trace(self._nested(node), 0)
        if isinstance(node, exp.AggFunc):
            return self._aggregate(scope, node)
        # Aggregate FILTER predicates are skipped by the whole-query simplifier.
        if isinstance(node, exp.Filter) and _false(simplify(node.expression.copy(), dialect="trino")):
            return _EMPTY
        if isinstance(node, exp.Coalesce):
            result = _EMPTY
            for arg in node.iter_expressions():
                result |= self._value(scope, arg)
                if self._non_null(arg):
                    break
            return result
        if isinstance(node, exp.Is) and isinstance(node.expression, exp.Null) and self._non_null(node.this):
            return _EMPTY
        if isinstance(node, (exp.GTE, exp.GT, exp.LT, exp.LTE, exp.EQ, exp.NEQ)):
            if node.left == node.right and self._non_null(node.left):
                return _EMPTY
            if self._count(node.left):
                if (
                    isinstance(node.right, exp.Neg)
                    and node.right.this.is_number
                    and not _zero(node.right.this)
                ):
                    return _EMPTY
                if _zero(node.right) and isinstance(node, (exp.GTE, exp.LT)):
                    return _EMPTY
        if isinstance(node, exp.Mul) and any(_zero(x.unnest()) for x in (node.left, node.right)):
            return _EMPTY
        if isinstance(node, exp.Sub):
            left, right = node.left.unnest(), node.right.unnest()
            if left == right:
                return _EMPTY
            if isinstance(left, exp.Add) and left.right.unnest() == right:
                return self._value(scope, left.left)
        if isinstance(node, exp.If) and isinstance(node.this, exp.Boolean):
            branch = node.args.get("true" if node.this.this else "false")
            return self._value(scope, branch) if branch is not None else _EMPTY
        if isinstance(node, exp.Case) and node.this is None:
            *branches, default = _simple_case(node)
            if all(b.args["true"] == default for b in branches):
                return self._value(scope, default)
            return self._value(scope, default) | _EMPTY.union(*(self._value(scope, b) for b in branches))
        return self._children(scope, node)

    def _nested(self, query: exp.Expr) -> Scope:
        nested = self.scopes.get(id(query.unnest()))
        if nested is None:
            raise OptimizeError("missing nested query")
        return nested
