"""A small evaluator of typed plans over hand-built rows, for developer tests only.

It reads the plan shapes the span tests use: row filters, groups keyed by any fields, count,
count_if, sums with or without a condition, max and min, group filters, a peak over groups,
parent rollups with a parent opening day, and the results (distinct entity, count, sum). It
never touches a release, a compiler or SQL; it only gives each candidate plan its number on
populations built to separate correct readings from wrong ones.
"""

from __future__ import annotations

_CMP = {
    "eq": lambda a, b: a == b,
    "ne": lambda a, b: a != b,
    "gt": lambda a, b: a > b,
    "ge": lambda a, b: a >= b,
    "lt": lambda a, b: a < b,
    "le": lambda a, b: a <= b,
}


def row(
    entity: str, day: int, status: str, area: str = "Dune", cents: int = 0, opened: int = 0, units: int = 0
) -> dict:
    return dict(entity=entity, day=day, status=status, area=area, cents=cents, opened=opened, units=units)


def _term(term: object, x: dict, scope: dict) -> object:
    if isinstance(term, list) and term[:1] in (["state"], ["place"], ["zone"]):
        return term[1]
    if isinstance(term, list) and term[:1] == ["days"]:
        a, b = _term(term[1], x, scope), _term(term[2], x, scope)
        assert isinstance(a, int) and isinstance(b, int)
        return b - a
    if isinstance(term, str):
        if term in scope:
            return scope[term]
        return x[term]
    return term


def holds(pred: object, x: dict, scope: dict | None = None) -> bool:
    scope = scope or {}
    assert isinstance(pred, list)
    op = pred[0]
    if op == "and":
        return all(holds(p, x, scope) for p in pred[1:])
    if op == "or":
        return any(holds(p, x, scope) for p in pred[1:])
    if op == "not":
        return not holds(pred[1], x, scope)
    a, b = _term(pred[1], x, scope), _term(pred[2], x, scope)
    if a is None or b is None:
        return False
    return _CMP[op](a, b)


def _number(term: object, x: dict) -> int:
    v = _term(term, x, {})
    assert isinstance(v, int)
    return v


def aggregate(spec: list, rows: list[dict]) -> int | None:
    kind = spec[0]
    if kind == "count":
        return len(rows)
    if kind == "count_if":
        return sum(1 for x in rows if holds(spec[1], x))
    inner = spec[1]
    if isinstance(inner, list) and inner[:1] == ["if"]:
        picked = [_number(inner[2], x) for x in rows if holds(inner[1], x)]
        if kind == "sum":
            return sum(picked)
    else:
        picked = [_number(inner, x) for x in rows]
        if kind == "sum":
            return sum(picked)
    assert kind in ("max", "min")
    if not picked:
        return None
    return max(picked) if kind == "max" else min(picked)


def _test(pred: list, out: dict) -> bool:
    op = pred[0]
    if op == "and":
        return all(_test(p, out) for p in pred[1:])
    if op == "not":
        return not _test(pred[1], out)

    def value(t: object) -> object:
        if isinstance(t, str):
            return out[t]
        if isinstance(t, list) and t[:1] == ["days"]:
            a, b = value(t[1]), value(t[2])
            if not (isinstance(a, int) and isinstance(b, int)):
                return None
            return b - a
        if isinstance(t, list) and t[:1] in (["state"], ["place"], ["zone"]):
            return t[1]
        return t

    if isinstance(pred[1], str) and pred[1] not in out:
        raise AssertionError(f"Unknown output {pred[1]}")
    a, b = value(pred[1]), value(pred[2])
    if a is None or b is None:
        return False
    return _CMP[op](a, b)


def _total(groups: dict, name: str) -> int:
    total = 0
    for out in groups.values():
        v = out[name]
        assert isinstance(v, int)
        total += v
    return total


def evaluate(plan: dict, rows: list[dict], parents: dict[str, int] | None = None) -> int:
    """The number one plan returns over the rows (entity, day, status, area, cents, opened).

    `parents` (entity -> opening day) lists every parent for a parent-grain plan, with or
    without rows.
    """
    if plan.get("grain") == "parent":
        assert parents is not None
        kept = rows
        for s in plan.get("before", []):
            assert s[0] == "filter"
            kept = [x for x in kept if holds(s[1], x)]
        groups: dict[str, dict[str, int | None]] = {}
        for entity, opened in parents.items():
            own = [x for x in kept if x["entity"] == entity]
            out: dict[str, int | None] = {n: aggregate(s, own) for n, s in plan.get("rollup", {}).items()}
            out["opened"] = opened
            groups[entity] = out
        for s in plan["steps"]:
            assert s[0] == "filter"
            groups = {k: o for k, o in groups.items() if _test(s[1], o)}
        result = plan["result"]
        if result == ["count"]:
            return len(groups)
        return _total(groups, result[1])
    groups_by: dict[tuple, dict] | None = None
    keys: list[str] = []
    peak: int | None = None
    for s in plan["steps"]:
        if s[0] == "filter" and groups_by is None:
            rows = [x for x in rows if holds(s[1], x)]
        elif s[0] == "group" and s[1] == [] and groups_by is not None:
            ((_, spec),) = s[2].items()
            values = [v for o in groups_by.values() if isinstance(v := o[spec[1]], int)]
            peak = (max(values) if spec[0] == "max" else min(values)) if values else 0
        elif s[0] == "group":
            keys = s[1]
            buckets: dict[tuple, list[dict]] = {}
            for x in rows:
                buckets.setdefault(tuple(x[k] for k in keys), []).append(x)
            groups_by = {k: {n: aggregate(sp, v) for n, sp in s[2].items()} for k, v in buckets.items()}
        elif s[0] == "filter":
            assert groups_by is not None
            groups_by = {k: o for k, o in groups_by.items() if _test(s[1], o)}
        else:
            raise AssertionError(f"Unsupported step {s[0]}")
    result = plan["result"]
    if peak is not None:
        return peak
    if result == ["distinct", "entity"]:
        assert groups_by is not None and "entity" in keys
        return len({k[keys.index("entity")] for k in groups_by})
    if result == ["count"]:
        return len(rows) if groups_by is None else len(groups_by)
    assert groups_by is not None
    return _total(groups_by, result[1])
