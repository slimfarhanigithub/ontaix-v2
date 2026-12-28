"""Assemble one typed program from small constrained choices over grounded mentions.

The model fills a few enumerated slots. It never writes an expression, an
identifier, a literal or SQL. Every option is offered only when the wording
grounds it. The wording, not the model, fixes the Boolean structure, the
ranking order and which values qualify a group rather than the reported
events. Every assembled program passes the released compiler, the mention
consistency check, the unit checks and the shared scalar screen. Any conflict
or unrepresentable structure raises, and the caller must not plan or read.
"""

from __future__ import annotations

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import intent_legacy, intent_path
from trial.bound_path import _object
from trial.compose_mentions import Grounding, Mention
from trial.frame_cardinality import widened
from trial.portable_admission import screen
from trial.relation_path import _consistent
from trial.relation_terms import requested

KEEP, EXCLUDE, GROUP = "keep only", "exclude", "group test"
UNITS, CENTS, THRESHOLD = "event units", "event cents", "group threshold"

# Each result, the grounded noun it needs, and its typed meaning.
_RESULTS = {
    "rows": ("@event", ["count"]),
    "entities": ("@entity", ["distinct", "entity"]),
    "areas": ("@area", ["distinct", "area"]),
    "days": ("day", ["distinct", "day"]),
    "months": ("month", ["distinct", ["month", "day"]]),
    "units": ("@units", ["sum", "units"]),
    "cents": ("@cents", ["sum", "cents"]),
}
# Each group option, the grounded nouns it needs and its compiled keys.
_PER: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "entity": (("@entity",), ("entity",)),
    "area": (("@area",), ("area",)),
    "day": (("day",), ("day",)),
    "month": (("month",), ("v0",)),
    "entity day": (("@entity", "day"), ("entity", "day")),
    "area day": (("@area", "day"), ("area", "day")),
}
# Two-key groups need an explicit per-day scope such as "on one calendar day".
_DAILY = ("entity day", "area day")
# The objects a group count may report, and the key that identifies them.
_COUNTED = {
    "entity": {"entities": "entity"},
    "area": {"areas": "area"},
    "day": {"days": "day"},
    "month": {"months": "v0"},
    "entity day": {"entities": "entity", "days": "day"},
    "area day": {"areas": "area", "days": "day"},
}
_TOTALS: dict[str, tuple[str, str | None]] = {
    "events": ("@event", None),
    "units": ("@units", None),
    "cents": ("@cents", None),
    "distinct days": ("day", "day"),
    "distinct areas": ("@area", "area"),
    "distinct entities": ("@entity", "entity"),
}
_HINT_TOTAL = {
    "events": "events",
    "units": "units",
    "cents": "cents",
    "days": "distinct days",
    "areas": "distinct areas",
    "entities": "distinct entities",
}
_REPORTED = {"rows": ["count"], "units": ["sum", "units"], "cents": ["sum", "cents"]}
_MEMBERSHIP = {"state": ("status", "state"), "area": ("area", "place"), "region": ("region", "zone")}
# Only these cues read as an event filter when objects are counted.
_EVENT_NEGATIONS = frozenset({"excluding", "except", "other than"})
# Tokens that may join two alternatives of one kind, or attach a value to a ranked event.
_JOIN = frozenset({"or", "and", ",", "nor", "either", "at", "in", "on", "from", "the", "a", "an", "@event"})
_ATTACH = frozenset({"at", "in", "on", "from", "was", "were", "with"})
_CLAUSE = frozenset({",", ";", "?", "."})
_UNIVERSAL = frozenset({"only", "just", "solely", "exclusively"})
# Whether a group test also holds for a group with no qualifying events. Such
# groups are never enumerated, so a test that admits zero fails closed.
_ZERO = {
    "ge": lambda n: 0 >= n,
    "gt": lambda n: 0 > n,
    "le": lambda n: 0 <= n,
    "lt": lambda n: 0 < n,
    "eq": lambda n: n == 0,
}


_ADDITIVE = frozenset({"sum", "summed", "net", "signed", "combined", "totalled", "totaled", "totalling"})
_ADDITIVE |= {"totaling", "added", "add", "total"}
_COUNTING = frozenset({"number", "count", "counted", "counting"})


def _units(r: Release) -> dict[str, str]:
    return {label: unit for label, unit in intent_path.labels(r).items() if unit in _RESULTS}


def _measures(g: Grounding) -> set[str]:
    """The result units the wording permits. The model cannot swap the requested measure.

    A unit named by the existing request reader is the only option. Otherwise
    wording that only totals offers only released sums, and wording that only
    counts offers only counts. Mixed or silent wording keeps every grounded unit,
    and the consistency check still requires each named measure to be used.
    """
    grounded = {unit for unit, (noun, _) in _RESULTS.items() if noun in g.nouns}
    asked = requested(g.question, g.text)
    if asked in _RESULTS:
        return grounded & {asked}
    words = set(g.tokens)
    adds = bool(words & _ADDITIVE) or "how much" in g.text
    counts = bool(words & _COUNTING) or "how many" in g.text
    if adds and not counts:
        return grounded & {"units", "cents"}
    if counts and not adds:
        return grounded - {"units", "cents"}
    return grounded


def menu(g: Grounding, release: Release) -> dict:
    """Offer only options grounded in the wording. An empty slot fails closed."""
    r = _checked(release)
    allowed = _measures(g)
    results = [label for label, unit in _units(r).items() if unit in allowed]
    require(bool(results))
    per = [
        name
        for name, (needs, _) in _PER.items()
        if all(n in g.nouns for n in needs) and (name not in _DAILY or g.daily)
    ]
    totals = [
        name
        for name, (noun, key) in _TOTALS.items()
        if noun in g.nouns and any(key not in _PER[p][1] for p in per)
    ]
    if not totals:
        per = []
    if g.daily:
        require(any(p == "day" or p in _DAILY for p in per))
    # An ordering cue cannot be dropped. Ranking is by calendar day and keeps all
    # ties: the release has no time of day, and an ID never orders events.
    picks = [g.pick + " day"] if g.pick and "@entity" in g.nouns else []
    require(bool(picks) == bool(g.pick))
    roles: dict[str, list[str]] = {}
    for m in g.mentions:
        if m.kind == "number":
            options = []
            if m.hint in ("", "units") and "@units" in g.nouns:
                options.append(UNITS)
            if m.hint in ("", "cents") and "@cents" in g.nouns:
                options.append(CENTS)
            if per and (not m.hint or _HINT_TOTAL[m.hint] in totals):
                options.append(THRESHOLD)
        elif m.negated:
            options = [EXCLUDE]
        else:
            options = [KEEP] + ([GROUP] if per and m.kind != "region" else [])
        require(bool(options))
        roles[m.key] = options
    slots: dict = dict(result=results, per=["none", *per], total=["none", *totals], pick=picks or ["none"])
    if roles:
        slots["mentions"] = roles
    return slots


def schema(slots: dict) -> dict:
    props = {key: dict(enum=values) for key, values in slots.items() if key != "mentions"}
    if "mentions" in slots:
        roles = {key: dict(enum=values) for key, values in slots["mentions"].items()}
        props["mentions"] = _object(list(roles), **roles)
    return _object(["compose"], compose=_object(list(props), **props))


def _clause(kind: str, mentions: list[Mention]) -> list | str:
    """Alternatives of one kind form a membership test."""
    if kind == "flag":
        require(len(mentions) == 1)
        return "flag"
    if kind == "weekday":
        # A disjunction of derived values is not a released membership test.
        require(len(mentions) == 1)
        (m,) = mentions
        return [m.op, ["weekday", "day"], m.value]
    field, tag = _MEMBERSHIP[kind]
    values = list(dict.fromkeys(m.value for m in mentions))
    tests = [["eq", field, [tag, v]] for v in values]
    return tests[0] if len(tests) == 1 else ["or", *tests]


def _clauses(mentions: list[Mention], negate: bool) -> list:
    kinds = list(dict.fromkeys(m.kind for m in mentions))
    out = []
    for kind in kinds:
        clause = _clause(kind, [m for m in mentions if m.kind == kind])
        out.append(["not", clause] if negate else clause)
    return out


def _all(clauses: list) -> list | str | None:
    if not clauses:
        return None
    return clauses[0] if len(clauses) == 1 else ["and", *clauses]


def _total(name: str, test: list | str | None) -> list:
    if name == "events":
        return ["count_if", test] if test is not None else ["count"]
    key = _TOTALS[name][1]
    if key is None:
        return ["sum", ["if", test, name, 0]] if test is not None else ["sum", name]
    return ["distinct", ["if", test, key]] if test is not None else ["distinct", key]


def _structure(g: Grounding, roles: dict[str, str], unit: str, per: str) -> None:
    """The compiled form is a conjunction of per-kind alternatives. Refuse anything else.

    An "or" may only join values of one kind and role. Each kind and role must
    form one run, so "A at X or B at Y" and "A or at X" never become a product
    or a conjunction. Joined by "and", two values pool events only when events
    are reported. Counting objects that have both needs two tests.
    """
    ordered = list(g.mentions)
    for a, b in zip(ordered, ordered[1:], strict=False):
        between = set(g.tokens[a.index + 1 : b.index])
        same = a.kind == b.kind and roles[a.key] == roles[b.key] and a.kind != "number"
        if between & {"or", "nor", "either"}:
            require(same)
        if same:
            require(between <= _JOIN)
            if "and" in between and roles[a.key] != EXCLUDE:
                require(roles[a.key] == KEEP and per == "none" and unit in _REPORTED)
    last: dict[tuple[str, str], int] = {}
    for position, m in enumerate(ordered):
        key = (m.kind, roles[m.key])
        require(key not in last or last[key] == position - 1)
        last[key] = position


def assemble(g: Grounding, choice: object, release: Release) -> dict:
    """Build and check one typed program. Raise on any semantic conflict."""
    r = _checked(release)
    slots = menu(g, r)
    if not isinstance(choice, dict) or set(choice) != set(slots):
        raise ValueError("Slots do not match the offered options")
    picked: dict[str, str] = {}
    for key, options in slots.items():
        value = choice[key]
        if key == "mentions":
            if not isinstance(value, dict) or set(value) != set(options):
                raise ValueError("Mention roles do not match")
            for name, role in value.items():
                require(isinstance(name, str) and isinstance(role, str) and role in options[name])
        else:
            require(isinstance(value, str) and value in options)
            picked[key] = str(value)
    mentioned = choice.get("mentions", {})
    roles = {str(k): str(v) for k, v in mentioned.items()} if isinstance(mentioned, dict) else {}
    unit = _units(r)[picked["result"]]
    per, total, pick = picked["per"], picked["total"], picked["pick"]

    keep = [m for m in g.mentions if roles[m.key] == KEEP]
    excluded = [m for m in g.mentions if roles[m.key] == EXCLUDE]
    grouped = [m for m in g.mentions if roles[m.key] == GROUP]
    events = [m for m in g.mentions if roles[m.key] in (UNITS, CENTS)]
    thresholds = [m for m in g.mentions if roles[m.key] == THRESHOLD]

    require((per == "none") == (total == "none"))
    require(per == "none" or pick == "none")
    require(not g.each or per != "none" or pick != "none")
    require(not g.daily or per == "day" or per in _DAILY)
    # "Keep negative values" restates a signed sum. A count has no sign to keep.
    require(not g.signed or unit in ("units", "cents"))
    asked = requested(g.question, g.text)
    require(asked not in _RESULTS or asked == unit)
    counts_objects = per != "none" or unit in ("entities", "areas", "days", "months")
    require(not counts_objects or all(m.negated in _EVENT_NEGATIONS for m in excluded))
    # "only ever recorded Drift", "checks only at Ridge": over a history this is a
    # universal test ("every event"), which an event filter cannot express.
    require(not counts_objects or not set(g.tokens) & _UNIVERSAL)
    for m in events:
        require(m.hint in ("", "units" if roles[m.key] == UNITS else "cents"))
    _structure(g, roles, unit, per)

    steps: list = []
    if pick != "none":
        # Values inside the ranked noun phrase ("the last Tinted treatment")
        # select before ranking. A value attached right after it ("their
        # earliest operation at Pulley") tests the ranked events.
        start, noun = g.pick_span
        require(noun > start and all(m.index > start for m in g.mentions))
        require(all(roles[m.key] == KEEP and m.kind != "number" for m in g.mentions))
        inner = [m for m in g.mentions if m.index < noun]
        outer = [m for m in g.mentions if m.index > noun]
        if g.pick_day:
            # "on the first day of each batch": whether a filter selects the
            # day or the events reported on it is ambiguous, so refuse any.
            require(not g.mentions)
        if outer:
            require(set(g.tokens[noun + 1 : outer[0].index]) <= _ATTACH)
        first = pick.startswith("first")
        before = _all(_clauses(inner, False))
        if before is not None:
            steps.append(["filter", before])
        steps.append(["window", ["entity"], {"v0": ["min" if first else "max", "day"]}])
        ranked = _all([["eq", "day", "v0"], *_clauses(outer, False)])
        steps.append(["filter", ranked])
        result = _RESULTS[unit][1]
    else:
        measured = [[m.op, "units" if roles[m.key] == UNITS else "cents", m.value] for m in events]
        test = _all([*_clauses(keep, False), *_clauses(excluded, True), *measured])
        if test is not None:
            steps.append(["filter", test])
        if per != "none":
            require(len(thresholds) == 1)
            (bound,) = thresholds
            if bound.hint:
                require(_HINT_TOTAL[bound.hint] == total)
            # Values inside the counted noun phrase ("at least 2 Tinted
            # treatments") qualify the group. They must not filter what is reported.
            if bound.noun > bound.index:
                inside = [m for m in g.mentions if bound.index < m.index < bound.noun]
                require(all(roles[m.key] == GROUP for m in inside))
            if unit in _REPORTED:
                # Events are reported, so a filter would also shrink the total.
                # A qualifier after the counted noun in the same clause ("2
                # treatments that were Tinted", "2 treatments at Lichen")
                # qualifies the group, never the reported events.
                after = max(bound.noun, bound.index)
                stops = [k for k in range(after + 1, len(g.tokens)) if g.tokens[k] in _CLAUSE]
                end = stops[0] if stops else len(g.tokens)
                trailing = [m for m in g.mentions if after < m.index < end]
                require(all(roles[m.key] == GROUP for m in trailing))
                # "across all their treatments" asks for every event. No filter may apply.
                require(not keep or "all" not in g.tokens)
            keys = _PER[per][1]
            require(_TOTALS[total][1] not in keys)
            require(bound.op in _ZERO and not _ZERO[bound.op](bound.value))
            if per == "month":
                steps.append(["derive", {"v0": ["month", "day"]}])
            outputs = {"v1": _total(total, _all(_clauses(grouped, False)))}
            if unit in _REPORTED:
                outputs["v2"] = _REPORTED[unit]
                result = ["sum", "v2"]
            else:
                require(unit in _COUNTED[per])
                result = ["distinct", _COUNTED[per][unit]]
            steps += [["group", list(keys), outputs], ["filter", [bound.op, "v1", bound.value]]]
        else:
            require(not thresholds and not grouped)
            result = _RESULTS[unit][1]

    plan: dict = dict(steps=steps, result=result)
    if isinstance(r, RelatedRelease):
        plan["grain"] = "detail"
    sql = widened(plan, r)
    require(_consistent(g.question, plan, r))
    produced = intent_legacy.output(plan)
    require(produced is None or produced == unit)
    require(screen(sql, r) is None)
    described = dict(result=unit, per=per, total=total, pick=pick)
    for m in g.mentions:
        detail = f"{m.op} {m.value}" if m.kind == "number" else m.label
        described[m.key] = f"{roles[m.key]} {detail}"
    return dict(typed=plan, report=unit, roles=described)
