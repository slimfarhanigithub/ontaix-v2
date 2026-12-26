"""Scalar extrema after a second grouping, using only released axes and units."""

from __future__ import annotations

import re

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.clause_program import prepare
from trial.portable_admission import eligible
from trial.relation_path import _ERRORS, _consistent
from trial.relation_terms import link
from trial.role_path import _normalized
from trial.semantic_terms import atom

_HIGH = r"(?:largest|highest|greatest|maximum)"
_LOW = r"(?:smallest|lowest|least|minimum)"
_LIMIT = rf"({_HIGH}|{_LOW})"
_UNIT = r"(@units|@cents)"
_MEASURE = r"(?:the )?(?:signed |net |total )?" + _UNIT
_ASK = r"(?:what (?:was|is)|find|compute|calculate) (?:the )?"
_SUM = r"(?:sum|total|add up)"


def _extreme(word: str) -> str:
    return "max" if re.fullmatch(_HIGH, word) else "min"


def _match(pattern: str, text: str) -> re.Match:
    m = re.fullmatch(pattern, text)
    if not m:
        raise ValueError
    return m


def _overrun(parts: list[str]) -> dict:
    """Rank all signed excesses. The output need not be the ranking measure."""
    choose, ties, output = parts
    scope = _match(
        r"(?:for|within|in) (?:each|every) @region (?:, )?(?:select|find|take|pick) "
        r"(?:(?:the|all) )?@entity with (?:the )?" + _LIMIT + r" positive (.+)",
        choose,
    )
    _match(
        r"(?:difference between (?:the )?(?:total|net) @cents and "
        r"|overrun of (?:the )?(?:total|net) @cents over "
        r"|(?:total|net) @cents minus )"
        r"(?:the |their |its )?@budget",
        scope[2],
    )
    _match(
        r"(?:include|keep|retain) (?:all )?ties"
        r"(?: and (?:skip|exclude|omit) @region (?:without an|with no) overrun)?",
        ties,
    )
    # 'Difference between' alone could refer to an absolute gap.
    require("overrun" in choose or "overrun" in ties or " minus " in choose)
    selected = r"(?:the selected|these|those|the chosen) @entity"
    if out := re.fullmatch(rf"(?:across|for) {selected} , how many {_UNIT} were recorded in total", output):
        # A count of monetary events is not a net amount.
        require(out[1] == "@units")
    else:
        out = _match(rf"(?:{_SUM} |{_ASK}total ){_MEASURE} (?:for|of|across) {selected}", output)
    measure = out[1][1:]
    op = _extreme(scope[1])
    summary = dict(v0=["sum", "cents"])
    if measure == "units":
        summary["v1"] = ["sum", measure]
    plan = dict(
        grain="parent",
        rollup=summary,
        steps=[
            ["derive", dict(v2=["sub", "v0", "budget"])],
            ["filter", ["gt", "v2", 0]],
            ["window", ["region"], dict(v3=[op, "v2"])],
            ["filter", ["eq", "v2", "v3"]],
        ],
        result=["sum", "v1" if measure == "units" else "v0"],
    )
    roles = dict(
        per="parent then region",
        measure=measure,
        operation=op + " positive excess of signed cents over parent amount",
        total="include every tied parent",
    )
    return dict(report=measure, typed=plan, roles=roles)


def _spread(parts: list[str], e: EventRelease) -> dict:
    """A missing permitted area adds zero to the extrema. An active one may be negative."""
    clauses = []
    for part in parts:
        front = re.fullmatch(rf"for each @area , ({_SUM} {_MEASURE})", part)
        clauses.extend([front[1] + " by @area"] if front else part.split(" , "))
    asked = grouped = zero = False
    count = len(e.permitted_areas)
    for c in clauses:
        if m := re.fullmatch(
            rf"{_ASK}(?:range of (?:total|net) {_UNIT} (?:by|per) @area"
            rf"|difference(?: in {_UNIT})? between (?:the )?{_HIGH} and (?:the )?{_LOW} "
            rf"@area totals(?: in {_UNIT})?)",
            c,
        ):
            require(not asked and sum(bool(unit) for unit in m.groups()) <= 1)
            asked = True
        elif m := re.fullmatch(
            rf"{_SUM} {_MEASURE}(?: across all @event)? (?:for each(?: of the (\d+))?|by|per) @area", c
        ):
            require(not grouped and (not m[2] or int(m[2]) == count))
            grouped = True
        else:
            missing = r"(?:(?:any|each|every) )?@area (?:with no|without) @event"
            _match(rf"(?:use|using|allow) 0 for {missing}|(?:count|treat) {missing} as 0", c)
            require(not zero)
            zero = True
    require(asked and zero)
    # An explicit grouping clause may supply the unit of a later reference to totals.
    (unit,) = set(re.findall(_UNIT, " ".join(parts)))
    metric = unit[1:]
    absent = ["lt", "v3", count]
    low = ["if", ["and", absent, ["gt", "v1", 0]], 0, "v1"]
    high = ["if", ["and", absent, ["lt", "v2", 0]], 0, "v2"]
    plan = dict(
        steps=[
            ["group", ["area"], dict(v0=["sum", metric])],
            ["group", [], dict(v1=["min", "v0"], v2=["max", "v0"], v3=["count"])],
        ],
        result=["sum", ["sub", high, low]],
    )
    roles = dict(
        per="area",
        measure=metric,
        operation="signed sum including empty areas as zero",
        total="highest minus lowest",
    )
    return dict(report=metric, typed=plan, roles=roles)


def _daily(parts: list[str], e: EventRelease, r: Release) -> dict:
    """Test unanimity against the whole day before counting qualifying days."""
    criteria, cutoff, total = parts
    match = _match(
        r"for (?:each|every) (@entity|@area) (?:, )?(?:identify|find|keep) (?:dates|days) "
        r"(?:when|where|on which) "
        r"(?:it (?:recorded|had|logged) at least 1 @event , )?"
        r"(?:every|all|each) @event (?:(?:was|were|reported|had status) )?(@s\d+)"
        r"( and no @note (?:equalled|equaled|was|equals) (?:exactly )?hold)?",
        criteria,
    )
    axis, state, marker = match.groups()
    by = axis[1:]
    threshold = _match(
        rf"for {axis} with (at least|exactly|more than) ([1-9]\d{{0,8}}) (?:such|qualifying) (?:day|date)s? "
        rf"(?:, )?(?:find|take|calculate) (?:the )?{_LIMIT} daily "
        rf"(?:{_MEASURE} (?:sum|total)|(?:sum|total) of {_MEASURE})"
        rf"(?: (?:among|on|across) (?:those|the qualifying) (?:dates|days))?",
        cutoff,
    )
    op = _extreme(threshold[3])
    noun = r"(?:minima|minimums)" if op == "min" else r"(?:maxima|maximums)"
    _match(rf"(?:{_ASK}sum of|{_SUM}) (?:those|the|these) {axis} {noun}", total)
    cmp = {"at least": "ge", "exactly": "eq", "more than": "gt"}[threshold[1]]
    n = int(threshold[2])
    measure = (threshold[4] or threshold[5])[1:]
    fields = dict(v0=["count"], v1=["count_if", atom(state, r)])
    test = ["eq", "v0", "v1"]
    if marker:
        require(e.definition == "marker")
        fields["v2"] = ["count_if", "flag"]
        test = ["and", test, ["eq", "v2", 0]]
    fields["v3"] = ["sum", measure]
    plan = dict(
        steps=[
            ["group", [by, "day"], fields],
            ["filter", test],
            ["group", [by], dict(v4=["count"], v5=[op, "v3"])],
            ["filter", [cmp, "v4", n]],
        ],
        result=["sum", "v5"],
    )
    name = e.states[int(state[2:])][0]
    roles = dict(
        per=by + " and day",
        measure=measure,
        operation="all " + name + (" and no exact HOLD" if marker else ""),
        total=f"sum of {op} daily totals with {threshold[1]} {n} qualifying dates",
    )
    return dict(report=measure, typed=plan, roles=roles)


def options(question: str, release: Release) -> list[dict]:
    try:
        r = _checked(release)
        require(type(question) is str and 0 < len(question) <= 1500 and eligible(question, r))
        q = _normalized(question)
        text = link(q, r)
        require(len(text.split()) <= 160)
        parts = re.split(r" [?.;] ", text.removesuffix(" ?").removesuffix(" ."))
        if isinstance(r, RelatedRelease) and "@budget" in text:
            choice = _overrun(parts)
        else:
            e = r.detail if isinstance(r, RelatedRelease) else r
            if " daily " in text:
                require(" hold" not in text or bool(re.search(r"\bHOLD\b", question)))
                choice = _daily(parts, e, r)
            else:
                choice = _spread(parts, e)
            if isinstance(r, RelatedRelease):
                choice["typed"]["grain"] = "detail"
        plan = choice["typed"]
        require(_consistent(q, plan, r))
        prepare(plan, r)
        return [choice]
    except _ERRORS:
        return []
