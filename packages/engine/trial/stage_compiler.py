"""Lower stage specifications to the released typed plan language and verify each one.

Lowering is a pure function of the specification and the release. It emits
only operations the released compiler already accepts: filter, derive, group
and window steps, a parent grain with detail rollups, and one final scalar
that the compiler wraps so empty input is zero. A related release qualifies
each permitted parent once, including parents with no visible detail, so a
parent amount is never repeated per detail row. Every lowered plan must
compile, explain itself, keep every named value and field (shared
consistency check), report the requested unit, pass the shared scalar screen
and be admitted by the shared assessment before it can be offered. Any
failure drops that reading; nothing is repaired or guessed.
"""

from __future__ import annotations

from dataclasses import asdict

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import intent_legacy
from trial.frame_cardinality import prepare, widened
from trial.framework_compare import payload
from trial.portable_admission import assess, screen
from trial.relation_path import _ERRORS, _consistent
from trial.relation_terms import requested
from trial.stage_graph import Spec, Test, conj, specs
from trial.stage_ground import ground
from trial.suggestion_catalog import compact

# The unit each measure reports, as the shared output check names it.
UNIT = {
    "rows": "rows",
    "entities": "entities",
    "areas": "areas",
    "days": "days",
    "units": "units",
    "cents": "cents",
    "budget": "cents",
}
# The measure named by the shared request reader, when it names one.
_ASKED = {
    "rows": "rows",
    "entities": "entities",
    "areas": "areas",
    "days": "days",
    "units": "units",
    "cents": "cents",
    "parent": "budget",
}
_FINAL = {
    "rows": ["count"],
    "units": ["sum", "units"],
    "cents": ["sum", "cents"],
    "entities": ["distinct", "entity"],
    "areas": ["distinct", "area"],
    "days": ["distinct", "day"],
}
_ZERO = {
    "ge": lambda n: n <= 0,
    "gt": lambda n: n < 0,
    "le": lambda n: n >= 0,
    "lt": lambda n: n > 0,
    "eq": lambda n: n == 0,
}


class _Names:
    def __init__(self) -> None:
        self.next = 0

    def __call__(self) -> str:
        require(self.next < 10)
        self.next += 1
        return f"v{self.next - 1}"


def _agg(kind: str, pred: object) -> list:
    if kind in ("count", "rows"):
        return ["count"] if pred is None else ["count_if", pred]
    if kind in ("units", "cents"):
        return ["sum", kind] if pred is None else ["sum", ["if", pred, kind, 0]]
    key = {"days": "day", "areas": "area"}[kind]
    return ["distinct", key] if pred is None else ["distinct", ["if", pred, key]]


def _test(t: Test, outputs: dict, conds: list, name: _Names) -> None:
    if t.agg == "compare":
        a, b = name(), name()
        outputs[a] = _agg("count", t.pred)
        outputs[b] = _agg("count", t.value)
        conds.append([t.op, a, b])
    else:
        v = name()
        outputs[v] = _agg(t.agg, t.pred)
        conds.append([t.op, v, t.value])


def _zero(t: Test) -> bool:
    """Whether an entity with no matching rows passes the test."""
    return t.agg != "compare" and _ZERO[t.op](t.value)


def _names(node: object) -> set[str]:
    if isinstance(node, str):
        return {node}
    if isinstance(node, list):
        return set().union(*(_names(x) for x in node)) if node else set()
    return set()


def _parent(spec: Spec) -> dict:
    """One row per permitted parent, with detail rollups that are zero when nothing matches."""
    name = _Names()
    rollup: dict = {}
    conds: list = []
    tests = list(spec.tests)
    if spec.row is not None and not tests and spec.measure in ("entities", "budget"):
        # A detail condition on a parent count asks for parents with such a detail.
        tests.append(Test("count", None, "ge", 1))
    for t in tests:
        _test(t, rollup, conds, name)
    derive = None
    if spec.measure in ("rows", "units", "cents"):
        a = name()
        rollup[a] = _agg(spec.measure, spec.focus)
        result = ["sum", a]
        if spec.minus_budget:
            require(spec.measure == "cents" and spec.minus is None)
            c = name()
            derive, result = {c: ["sub", a, "budget"]}, ["sum", c]
        elif spec.minus is not None:
            b = name()
            rollup[b] = _agg(spec.measure, spec.minus)
            c = name()
            derive, result = {c: ["sub", a, b]}, ["sum", c]
    else:
        require(spec.measure in ("entities", "budget"))
        require(spec.focus is None and spec.minus is None and not spec.minus_budget)
        result = ["count"] if spec.measure == "entities" else ["sum", "budget"]
    steps: list = []
    guard = conj(spec.parent, *conds)
    if guard is not None:
        steps.append(["filter", guard])
    if derive is not None:
        steps.append(["derive", derive])
    plan: dict = dict(grain="parent", steps=steps, result=result)
    if rollup:
        plan["rollup"] = rollup
    if spec.row is not None:
        require(bool(rollup))
        plan["before"] = [["filter", spec.row]]
    return plan


def _detail(spec: Spec) -> dict:
    """Detail rows: ranking by calendar day with ties kept, or per-entity tests."""
    require(not spec.include_empty and spec.measure != "budget" and not spec.minus_budget)
    require("budget" not in _names(spec.parent))
    name = _Names()
    row = conj(spec.row, spec.parent)
    steps: list = []
    if spec.rank is not None:
        require(not spec.tests and spec.minus is None and spec.focus is None)
        pre = conj(row, spec.rank.pre)
        if pre is not None:
            steps.append(["filter", pre])
        v = name()
        steps.append(["window", ["entity"], {v: ["min" if spec.rank.first else "max", "day"]}])
        steps.append(["filter", conj(["eq", "day", v], spec.rank.post)])
        return dict(steps=steps, result=_FINAL[spec.measure])
    if row is not None:
        steps.append(["filter", row])
    if not spec.tests:
        if spec.minus is None:
            require(spec.focus is None)
            return dict(steps=steps, result=_FINAL[spec.measure])
        require(spec.measure in ("units", "cents"))
        a, b, c = name(), name(), name()
        steps.append(["group", [], {a: _agg(spec.measure, spec.focus), b: _agg(spec.measure, spec.minus)}])
        steps.append(["derive", {c: ["sub", a, b]}])
        return dict(steps=steps, result=["sum", c])
    if any(_zero(t) for t in spec.tests):
        # Entities are only known through their rows. After a row filter an
        # entity with no remaining rows would silently leave the population,
        # and "no rows at all" can never be observed without a parent table.
        require(row is None)
        require(all(t.pred is not None for t in spec.tests if _zero(t)))
    outputs: dict = {}
    conds: list = []
    if spec.measure in ("areas", "days"):
        # Distinct places or days of qualifying entities: keep the rows.
        require(spec.minus is None)
        for t in spec.tests:
            require(t.agg in ("count", "units", "cents", "compare"))
            _test(t, outputs, conds, name)
        steps.append(["window", ["entity"], outputs])
        steps.append(["filter", conj(*conds, spec.focus)])
        return dict(steps=steps, result=_FINAL[spec.measure])
    for t in spec.tests:
        _test(t, outputs, conds, name)
    derive = None
    if spec.measure == "entities":
        require(spec.focus is None and spec.minus is None)
        result = ["distinct", "entity"]
    else:
        require(spec.measure in ("rows", "units", "cents"))
        a = name()
        outputs[a] = _agg(spec.measure, spec.focus)
        result = ["sum", a]
        if spec.minus is not None:
            b = name()
            outputs[b] = _agg(spec.measure, spec.minus)
            c = name()
            derive, result = {c: ["sub", a, b]}, ["sum", c]
    steps.append(["group", ["entity"], outputs])
    steps.append(["filter", conj(*conds)])
    if derive is not None:
        steps.append(["derive", derive])
    return dict(steps=steps, result=result)


def lower(spec: Spec, release: Release) -> dict:
    """The typed plan of one specification. Deterministic; raises when not representable."""
    r = _checked(release)
    related = isinstance(r, RelatedRelease)
    if (
        related
        and spec.rank is None
        and spec.measure not in ("areas", "days")
        and all(t.agg not in ("days", "areas") for t in spec.tests)
    ):
        return _parent(spec)
    plan = _detail(spec)
    if related:
        plan["grain"] = "detail"
    return plan


def roles(spec: Spec) -> dict[str, str]:
    """A compact, deterministic description of every stage for review."""

    def text(value: object) -> str:
        return "none" if value is None else compact(value)

    out = dict(
        result=spec.measure,
        rows=text(spec.row),
        reported=text(spec.focus),
        tests=text([asdict(t) for t in spec.tests]) if spec.tests else "none",
        rank=text(asdict(spec.rank)) if spec.rank else "none",
        parents=text(spec.parent),
    )
    if spec.minus is not None or spec.minus_budget:
        out["minus"] = "parent amount" if spec.minus_budget else text(spec.minus)
    if spec.include_empty:
        out["empty parents"] = "included"
    return out


def _verify(question: str, readable: str, spec: Spec, r: Release) -> tuple[str, dict]:
    stage = "lower"
    try:
        plan = lower(spec, r)
        stage = "compile"
        explanation = prepare(plan, r).explanation
        sql = widened(plan, r)
        stage = "consistency"
        require(_consistent(readable, plan, r))
        stage = "unit"
        produced = intent_legacy.output(plan)
        require(produced is None or produced == UNIT[spec.measure])
        stage = "screen"
        require(screen(sql, r) is None)
        stage = "admission"
        packet = dict(answerable=True, sql=sql, missing=[])
        job = dict(question=question, arm="native", skip=None)
        require(assess(job, payload(compact(packet)), None, r).kind == "sql")
    except _ERRORS:
        return "rejected at " + stage, {}
    return "offered", dict(typed=plan, report=spec.measure, roles=roles(spec), explanation=explanation)


def audit(question: str, release: Release) -> dict:
    """Every stage of the deterministic reading of one question. No model, no data."""
    r = _checked(release)
    try:
        g = ground(question, r)
    except _ERRORS:
        return dict(grounded=False, readings=[])
    out: dict = dict(grounded=True, tokens=list(g.tokens), readings=[])
    try:
        found = specs(g, isinstance(r, RelatedRelease))
    except _ERRORS:
        out["graph"] = "rejected"
        return out
    out["graph"] = "read"
    try:
        asked = requested(g.question, g.text)
    except _ERRORS:
        asked = None
    seen: set[str] = set()
    for spec in found:
        item: dict = dict(spec=asdict(spec))
        if asked in _ASKED and _ASKED[asked] != spec.measure:
            item["verdict"] = "rejected at measure"
        else:
            verdict, selected = _verify(question, g.question, spec, r)
            item["verdict"] = verdict
            if selected:
                key = compact(selected["typed"])
                if key in seen:
                    item["verdict"] = "duplicate"
                else:
                    seen.add(key)
                    item.update(selected)
        out["readings"].append(item)
    return out


def readings(question: str, release: Release) -> list[dict]:
    """The verified, distinct readings of one question, in a fixed order."""
    found = audit(question, release)["readings"]
    offered = [x for x in found if x["verdict"] == "offered"]
    return [dict(typed=x["typed"], report=x["report"], roles=x["roles"]) for x in offered]
