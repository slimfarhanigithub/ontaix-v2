"""Lower a bounded HAVING expression into the released event calculation language.

Counts and totals use the event program's zero convention for absent contributions.
No text from the expression becomes executable SQL.
"""

from __future__ import annotations

from sqlglot import exp

from ontaix_engine.analytics.calculation import _check_size
from ontaix_engine.analytics.expressions import COMPARISONS, require, unpack
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.field_predicates import condition, parse_scalar
from trial.relation_program import compile_bound
from trial.semantic_groups import _empty_matches

_OPS = {exp.EQ: "eq", exp.NEQ: "ne", exp.LT: "lt", exp.LTE: "le", exp.GT: "gt", exp.GTE: "ge"}
_FIELDS = {"status", "area", "region", "flag", "units", "cents", "note", "day", "opened", "entity"}


def _and(terms: list) -> list | str:
    require(1 <= len(terms) <= 8)
    return terms[0] if len(terms) == 1 else ["and", *terms]


def _aggregate(node: exp.Expr, release: Release) -> list:
    predicates = []
    if type(node) is exp.Filter:
        require(type(node.expression) is exp.Where)
        predicates.append(condition(node.expression.this, release))
        node = node.this.unnest()
    if type(node) is exp.CountIf:
        require(set(node.args) == {"this"})
        return ["count_if", _and([*predicates, condition(node.this, release)])]
    require(type(node) in (exp.Count, exp.Sum) and not node.expressions and node.this is not None)
    total = type(node) is exp.Sum
    if node.this is None:
        raise ValueError("Missing aggregate input")
    value = node.this.unnest()
    distinct = type(value) is exp.Distinct
    if distinct:
        require(not total and len(value.expressions) == 1 and not value.args.get("on"))
        value = value.expressions[0].unnest()
    if type(value) is exp.Star:
        require(not distinct and not total and not any(value.args.values()))
        return ["count_if", _and(predicates)] if predicates else ["count"]

    if type(value) in (exp.Case, exp.If):
        if type(value) is exp.Case:
            require(value.this is None and len(value.args["ifs"]) == 1)
            branch, other = value.args["ifs"][0], value.args.get("default")
        else:
            branch, other = value, value.args.get("false")
        if other is not None and type(other) is not exp.Null:
            require(total and type(other) is exp.Literal and other.is_int and other.this == "0")
        predicates.append(condition(branch.this, release))
        value = branch.args["true"].unnest()
    if type(value) is exp.Literal and value.is_int and value.this == "1":
        require(not distinct and (not total or bool(predicates)))
        return ["count_if", _and(predicates)] if predicates else ["count"]
    require(type(value) is exp.Column and type(value.this) is exp.Identifier)
    require(not value.this.quoted and set(value.args) == {"this"})
    field = value.name.lower()
    require(field in _FIELDS)
    if total:
        require(field in ("units", "cents"))
        return ["sum", ["if", _and(predicates), field, 0] if predicates else field]
    if distinct:
        # A nonmatch contributes NULL, never a distinct sentinel.
        return ["distinct", ["if", _and(predicates), field] if predicates else field]
    return ["count_if", _and([*predicates, ["not", ["null", field]]])]


def _comparisons(node: exp.Expr):
    node = node.unnest()
    if type(node) is exp.And:
        yield from _comparisons(node.this)
        yield from _comparisons(node.expression)
        return
    require(type(node) in _OPS)
    yield _OPS[type(node)], node.this.unnest(), node.expression.unnest()


def _fields(term: object) -> set[str]:
    if isinstance(term, str):
        require(term in _FIELDS or term == "budget")
        return {term}
    if type(term) in (bool, int):
        return set()
    op, args = unpack(term)
    if op in ("zone", "place", "state"):
        return set()
    require(op in (*COMPARISONS, "and", "or", "not", "null"))
    if op in ("and", "or"):
        require(2 <= len(args) <= 8)
    return set().union(*(_fields(arg) for arg in args))


def _conjuncts(test: list | str):
    if isinstance(test, list) and test[0] == "and":
        for item in test[1:]:
            yield from _conjuncts(item)
    else:
        yield test


def _scopes(filters: list) -> tuple[list, list]:
    """Split only conjunctions. Mixed expressions require detail grain and fail compiler validation."""
    parents, events = [], []
    for _, test in filters:
        scopes: list = []
        rows: list = []
        for term in _conjuncts(test):
            parent = _fields(term) & {"budget", "region", "opened"}
            (scopes if parent else rows).append(term)
        if scopes:
            parents.append(["filter", _and(scopes)])
        if rows:
            events.append(["filter", _and(rows)])
    return parents, events


def _admits_zero(test: list) -> bool:
    if test[0] == "ne":
        return not _empty_matches(["eq", *test[1:]])
    return _empty_matches(test)


def grouped(release: Release, by: str, having: str, filters: list) -> dict:
    """Count qualifying groups, retaining eligible parents even with no visible events."""
    require(by in ("entity", "area", "day") and isinstance(filters, list))
    _check_size({"steps": filters})
    linked = isinstance(release, RelatedRelease)
    for index, step in enumerate(filters):
        op, args = unpack(step)
        require(op == "filter" and len(args) == 1)
        if "budget" in _fields(args[0]):
            compare, pair = unpack(args[0])
            require(linked and index == 0 and compare in COMPARISONS)
            require(len(pair) == 2 and pair[0] == "budget" and type(pair[1]) is int)

    aggregates: dict[str, list] = {}
    derived: dict[str, list] = {}

    def store(outputs: dict, operation: list) -> str:
        for key, existing in outputs.items():
            if existing == operation:
                return key
        key = f"v{len(derived) + len(aggregates)}"
        outputs[key] = operation
        return key

    def column(node: exp.Expr) -> str:
        measure = _aggregate(node, release)
        if measure[0] == "sum" and isinstance(measure[1], list):
            # Widening requires a column as the argument of every SUM.
            measure = ["sum", store(derived, measure[1])]
        return store(aggregates, measure)

    tests = []
    for op, left, right in _comparisons(parse_scalar(having)):
        require(len(tests) < 8)
        lhs = column(left)
        if type(right) is exp.Neg:
            require(type(right.this) is exp.Literal and right.this.is_int)
            rhs = -int(right.this.this)
        elif type(right) is exp.Literal and right.is_int:
            rhs = int(right.this)
        else:
            rhs = column(right)
        tests.append([op, lhs, rhs])

    plan: dict = {"result": ["distinct", by]}
    derive = [["derive", derived]] if derived else []
    if linked and by == "entity" and all(_admits_zero(t) for t in tests):
        steps, detail = _scopes(filters)
        plan.update(grain="parent", before=detail + derive, rollup=aggregates)
    else:
        if linked:
            plan["grain"] = "detail"
        steps = [*filters, *derive, ["group", [by], aggregates]]
    plan["steps"] = [*steps, ["filter", _and(tests)]]
    compile_bound(plan, release)
    return plan
