"""Check proposed aggregate operands and group membership against linked language.

The independent group reader must bind the entire request. Compare the resulting
typed operations after resolving column names, never just a set of literals.
"""

from __future__ import annotations

import re

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.scoped_draft import Release
from trial.relation_groups import _NOUN, _REGIONS, _REPORT, _status_names, _subject, build

_AXIS = r"(?:@entity|@area|(?:calendar )?(?:days|dates))"
_DISTINCT = r"(?:(?:different|distinct|unique) )?"
_ACTIVE = r"(?:(?:that|which) )?(?:ever )?(?:log|logged|perform|performed|record|recorded|run|ran|running)"
_EVENT = r"(?:an? )?(@s\d+)(?: @event)?"


def _named_pair(body: str, parts: list[str], key: str) -> str:
    """Resolve the winning or losing status by name, independently of mention order."""
    header = re.fullmatch(
        rf"for each (@entity(?: in {_REGIONS})?)"
        r"(?: (?:that |which )?(?:had|reported|recorded|with) (.+?))? , compare (.+)",
        body,
    )
    if header is None or key != "entity" or not parts:
        raise ValueError("Unbound comparison subject")
    guard = header[2] or ""
    if guard:
        guard = re.sub(r"^an? (@s\d+(?: @event)?) at least once$", r"at least 1 \1", guard)
        guard += " and "
    comparison, _, convention = header[3].partition(" , ")
    target = re.fullmatch(
        r"(?:count (?:each |the )?@entity(?: once)? (?:if|where)|"
        r"(?:give me the number of|how many) @entity where) "
        r"(?:the )?(@s\d+) (?:count|total) (?:was|is) (?:strictly )?(higher|lower|greater|smaller)",
        parts.pop(),
    )
    if convention:
        parts.append(convention)
    comparison = re.sub(r"@area that (@s\d+) it\b", r"@area with \1", comparison)
    comparison = re.sub(r" (vs|versus) (@s\d+)$", r" \1 with \2", comparison)
    number = r"(?:(?:the )?(?:number|count) of )?"
    link = rf"(?:with|{_ACTIVE})"
    pair = re.fullmatch(
        rf"{number}{_DISTINCT}({_AXIS}) {link} {_EVENT} (?:with|against|versus|vs) "
        rf"(?:(?:the )?(?:number|count) )?(?:(?:of )?{_DISTINCT}({_AXIS}) )?{link} {_EVENT}",
        comparison,
    )
    if target is None or pair is None:
        raise ValueError("Comparison requires two operands and a direction")
    axis, left, other, right = pair.groups()
    require((not other or other == axis) and left != right and target[1] in (left, right))
    higher = target[2] in ("higher", "greater")
    op = "more" if higher == (left == target[1]) else "fewer"
    return f"how many {header[1]} had {guard}{op} {axis} with {left} than with {right}"


def _direct(body: str, key: str) -> str:
    history = re.fullmatch(
        rf"across the (?:full|entire) history of each ((?:{_REGIONS} )?@entity) , how many @entity (.+)",
        body,
    )
    if history:
        require(key == "entity" and not re.search(r"@a\d+\b", history[2]))
        body = f"how many {history[1]} {history[2]}"
    # Keep these substitutions local to complete, paired event descriptions.
    body = re.sub(
        rf"@area {_ACTIVE} {_EVENT} than (?:{_DISTINCT}@area )?{_ACTIVE} {_EVENT}(?=$| )",
        r"@area with \1 than with \2",
        body,
    )
    body = re.sub(
        rf"@area {_ACTIVE} {_EVENT} ((?:strictly )?(?:exceeds|outnumbers|is greater than)) "
        rf"the number {_ACTIVE} {_EVENT}(?=$| )",
        r"@area with \1 \2 the number of @area with \3",
        body,
    )
    body = re.sub(r" and (?:recorded|logged|reported) (?=@s\d+ )", " and had ", body)
    return re.sub(r"([+-]?\d+ @(cents|units)) and an? (?=@s\d+ @event$)", r"\1 and at least 1 ", body)


def _supplement(part: str, body: str, key: str, release: Release) -> str:
    """Translate shared-membership conventions into the reader's checked form."""
    noun = _NOUN[key]
    subject = "day" if key == "day" else "@" + key
    unit = r"(@area|@entity|day|date)"
    once = re.fullmatch(
        rf"(?:for each {noun} , )?count each {unit} once per (\w+)"
        r"(?: , even (?:if it appears in both groups|when both occurred that (day|date)))?",
        part,
    )
    if once:
        require(not once[3] or once[1] in ("day", "date"))
        return f"count each {once[1]} once per {once[2]} for each {subject}"
    overlap = re.fullmatch(
        rf"(?:count|include) (?:an?|each) {unit} (?:once )?on (?:each side|both sides) "
        r"(?:if|when) it (?:has|had|recorded|logged) both (\w+)",
        part,
    )
    if overlap:
        return f"count each {overlap[1]} once per {overlap[2]} for each {subject}"
    shared = re.fullmatch(rf"(?:an?|each) {unit} (?:can|may) count on both sides", part)
    if shared:
        return f"count each {shared[1]} once per status for each {subject}"
    absent = re.fullmatch(
        rf"(?:(?:treating|treat) an? (?:missing|absent) (\w+) as 0 {unit}s?|"
        rf"use 0 for an? (\w+) with no (@event|@area|@entity|days|dates))",
        part,
    )
    if absent:
        label, axis = absent[1] or absent[3], absent[2] or absent[4]
        require(label in _status_names(release))
        if axis == "@event":
            # An absent event can explain a missing status total only when the
            # comparison itself counts two status sets on an identifiable axis.
            axes = {a if a.startswith("@") else "day" for a in re.findall(_AXIS, body)}
            (axis,) = axes - {subject}
        return f"count each {axis.removesuffix('s')} once per {label} for each {subject}"
    if part == "an empty group counts as 0":
        return "treat missing counts as 0"
    return re.sub(r"^count (day|date)s with both ", r"count each \1 with both ", part)


def _read(text: str, key: str, release: Release) -> dict | None:
    require(not re.search(r"@s\d+ @entity\b", text))
    require(key == "entity" or not re.search(r"@r\d+\b", text))
    body, *parts = re.split(r" [?.;] ", text.removesuffix(" ?").removesuffix(" ."))
    if " compare " in body:
        body = _named_pair(body, parts, key)
    else:
        body = _direct(body, key)
    # A predicate directly attached to a parent, date or site cannot be
    # silently reassigned to one of the group's events.
    *_, population, rest = _subject(body, _REPORT[key])
    for clause in (population, rest):
        require(not re.match(r"(?:(?:that|which) )?@s\d+(?:$| ,| (?:and|but)\b)", clause))
    clauses = [body]
    for sentence in parts:
        for part in re.split(r"(?: ,)? and (?=use 0 )", sentence):
            clauses.append(_supplement(part, body, key, release))
    return build(" . ".join(clauses), release, _REPORT[key])


def _tree(value):
    if not isinstance(value, list):
        return value
    op, *args = value
    if op in ("and", "or"):
        return op, frozenset(_tree(x) for x in args)
    return op, *map(_tree, args)


def _comparison(op, lhs, rhs):
    if type(rhs) is not int:
        # A < B is the same comparison as B > A. Neither is A <= B.
        return ("gt", rhs, lhs) if op == "lt" else (op, lhs, rhs)
    if (op, rhs) == ("ge", 1):
        op, rhs = "gt", 0
    if rhs == 0 and op in ("gt", "eq") and lhs[0] == "distinct":
        # Event keys are non-null by contract. A positive conditional distinct
        # count witnesses exactly the same predicate as a positive row count.
        arg = lhs[1]
        if isinstance(arg, tuple) and arg[0] == "if" and arg[2] in _NOUN:
            lhs = ("count_if", arg[1])
    return op, lhs, rhs


def _signature(plan: dict) -> tuple:
    *steps, keep = plan["steps"]
    if "rollup" in plan:
        keys, columns = ["entity"], plan["rollup"]
        before = list(plan["before"])
    else:
        _, keys, columns = steps.pop()
        before, steps = steps, []
    derived = before.pop()[1] if before and before[-1][0] == "derive" else {}

    def measure(name):
        if type(name) is int:
            return name
        operation = columns[name]
        if operation[0] == "sum":
            return "sum", _tree(derived.get(operation[1], operation[1]))
        return _tree(operation)

    tests = keep[1][1:] if keep[1][0] == "and" else [keep[1]]
    constraints = frozenset(_comparison(op, measure(a), measure(b)) for op, a, b in tests)
    return (
        plan["result"],
        plan.get("grain"),
        keys,
        _tree(["and", *steps]),
        _tree(["and", *before]),
        constraints,
    )


def validate(text: str, plan: dict, release: Release) -> None:
    """Raise ValueError unless all predicates of a grouped() plan are justified."""
    try:
        key = plan["result"][1]
        expected = _read(text, key, release)
        require(expected is not None and _signature(expected) == _signature(plan))
    except (IndexError, KeyError, TypeError) as exc:
        raise ValueError("Unsupported grouped calculation") from exc
