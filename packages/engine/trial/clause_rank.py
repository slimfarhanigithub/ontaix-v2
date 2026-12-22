"""Bind complete, scoped top-N questions to typed grouping and ranking steps.

Three different selection rules are deliberately separate: include all ties at
an ordinal cutoff, take distinct score levels, or use a deterministic ID tie
break. A payment must say which events and partitions contribute.
"""

from __future__ import annotations

import re

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.relation_path import _ERRORS, _consistent
from trial.relation_terms import link
from trial.role_binding import validate_filters
from trial.role_path import _normalized
from trial.semantic_terms import atom

_PREFIX = re.compile(r"(?:within|in|for|at) (?:each|every) (@area|@region) , ")
_AXIS = {"@area": "area", "@region": "region"}
_SIZE = r"([1-9]\d{0,3})"
_EXTREME = r"(highest|greatest|largest|most|lowest|smallest|fewest|least)"
_TERM = r"(@units|@cents)"
_SCORE = rf"(?:total|combined|net|sum of) (?:signed )?{_TERM}"
_REQUEST = (
    r"(?:what (?:is|was) the (?:(?:single |combined )?(?:grand )?total(?: of)? |combined )?"
    r"|(?:sum|total|add up) (?:the )?)(?:net |signed )?"
)
_ORDER = "first second third fourth fifth sixth seventh eighth ninth tenth".split()


def _desc(word: str) -> bool:
    return word in ("highest", "greatest", "largest", "most")


def _clauses(text: str) -> list[str]:
    parts = [s.strip() for s in re.split(r"[.?;]", text) if s.strip()]
    require(2 <= len(parts) <= 8)
    if re.fullmatch(r"(?:return|use|give) 0 if (?:none(?: qualify)?|there are no winners)", parts[-1]):
        parts.pop()
    return parts


def _consume(clauses: list[str], pattern: str) -> re.Match:
    """Consume exactly one complete clause. Every caller rejects leftovers."""
    hits = [(i, m) for i, s in enumerate(clauses) if (m := re.fullmatch(pattern, s))]
    ((index, match),) = hits
    clauses.pop(index)
    return match


def _family(r: Release) -> str:
    event = r.detail if isinstance(r, RelatedRelease) else r
    return re.escape(event.fields[3].removesuffix("_code").replace("_", " ").lower())


def _row_cutoff(axis: str, n: int, descending: bool, tie: str | None = None) -> list:
    """The ID stabilizes ordering. Only an explicit tie break limits the number of winners."""
    order = ["row_by", ["v1", "desc" if descending else "asc"], ["entity", tie or "asc"]]
    position = ["window", [axis], {"v4": order}]
    take = ["le", "v4", n]
    if tie:
        return [position, ["filter", take]]
    # The worst of the first N scores exists even for smaller partitions.
    cutoff = ["min" if descending else "max", ["if", take, "v1"]]
    return [
        position,
        ["window", [axis], {"v5": cutoff}],
        ["filter", ["ge" if descending else "le", "v1", "v5"]],
    ]


def _levels(axis: str, n: int, descending: bool, eligible: list) -> list:
    """Iterate extrema over eligible scores, always retaining the last available level."""
    require(1 <= n <= 3)
    steps = []
    prior = ""
    bound: str | list = ""
    for i in range(n):
        predicate = eligible
        if prior:
            predicate = ["and", eligible, ["lt" if descending else "gt", "v1", prior]]
        key = f"v{4 + i}"
        level = ["max" if descending else "min", ["if", predicate, "v1"]]
        steps.append(["window", [axis], {key: level}])
        bound = ["if", ["null", key], bound, key] if prior else key
        prior = key
    comparison = ["ge" if descending else "le", "v1", bound]
    return [*steps, ["filter", ["and", eligible, comparison]]]


def _daily(clauses: list[str], axis: str, r: Release) -> tuple[str, dict]:
    """Eligibility and score are status-specific. The contribution includes the entire date."""
    direction = rf"(?:find|identify|select|take|pick) (?:the )?{_SIZE} {_EXTREME} distinct "
    head = clauses.pop(0).split(" , ")
    if len(head) == 2:
        clauses.append(head.pop())
    require(len(head) == 1)
    match = re.fullmatch(
        direction + rf"(?:daily|per day) totals of (?:signed |net )?{_TERM} "
        r"(?:(?:on|for|from) )?(@s\d+)(?: @event)?",
        head[0],
    )
    if match:
        size, extreme, score, status = match.groups()
        n = int(size)
    else:
        single = re.fullmatch(
            rf"(?:find|identify|select|take|pick) (?:the )?{_EXTREME} (?:daily|per day) total of "
            rf"(?:signed |net )?{_TERM} (?:(?:on|for|from) )?(@s\d+)(?: @event)?",
            head[0],
        )
        if not single:
            raise ValueError("Missing daily ranking")
        extreme, score, status = single.groups()
        n = 1
    _consume(
        clauses,
        rf"(?:(?:using|counting|include|use) only|only include) (?:days|dates) "
        rf"with (?:at least 1 )?{status}(?: @event)?",
    )
    all_events = rf"(?:all|every) (?:@event|{_family(r)})"
    location = rf"(?:at|in|within) each @{axis}"
    dates = r"on (?:those|(?:its|the|their) (?:chosen|selected)) (?:dates|days)"
    pay = _consume(
        clauses,
        _REQUEST + _TERM + rf" (?:across all @{axis} , (?:counting|including) "
        rf"{all_events} {location} {dates}|(?:from|of|for) {all_events} {dates} {location})",
    )[1]
    ordinal = (
        rf"|(?:dates?|days?) tied for first place(?: and skip @{axis} with no {status}(?: @event)?)?"
        if n == 1
        else ""
    )
    rule = _consume(
        clauses,
        r"(?:include|keep) (?:every|all) "
        r"(?:(?:dates?|days?) tied at (either|any|each) level|tied (?:dates?|days?)" + ordinal + r")",
    )
    require(rule[1] != "either" or n == 2)
    if clauses:
        _consume(
            clauses,
            rf"(?:use|take) all (?:available )?levels if there are fewer than {n}"
            + (
                rf"|use the sole level if there (?:is )?only 1 and skip @{axis} with no {status}(?: @event)?"
                if n == 2
                else ""
            ),
        )
    require(not clauses)
    test = atom(status, r)
    steps = [
        ["derive", {"v0": ["if", test, score[1:], 0]}],
        ["group", [axis, "day"], {"v1": ["sum", "v0"], "v2": ["sum", pay[1:]], "v3": ["count_if", test]}],
        *_levels(axis, n, _desc(extreme), ["gt", "v3", 0]),
    ]
    return pay[1:], dict(steps=steps, result=["sum", "v2"])


def _ordinal(clauses: list[str], descending: bool) -> int:
    match = _consume(
        clauses,
        rf"(?:take|choose|select|keep|pick) (?:the )?(first|top|bottom) {_SIZE} @entity "
        r"(?:(?:plus all ties with|including (?:everyone|all) tied (?:for|with)) "
        r"(?:the )?([a-z]+)|(?:, )?(?:including (?:all )?ties|with ties))"
        r"(?: , or all if fewer than ([1-9]\d{0,3}))?",
    )
    n = int(match[2])
    require(match[1] == "first" or match[1] == ("top" if descending else "bottom"))
    if match[3]:
        require(n <= len(_ORDER) and _ORDER[n - 1] == match[3])
    require(not match[4] or match[4] == match[2])
    return n


def _ranked(clauses: list[str], axis: str, r: Release) -> tuple[str, dict]:
    """Rank entities within a partition, independently specifying score and contribution scope."""
    eligibility = r"with (?:at least ([1-9]\d{0,3})|a|an) (@s\d+|failed) @event"
    match = re.fullmatch(
        rf"rank @entity (?:{eligibility} )?by {_SCORE} (?:on|from|for) "
        r"(@s\d+|failed) @event , (highest|lowest) first",
        clauses.pop(0),
    )
    if not match:
        raise ValueError("Unknown group selection")
    minimum, qualifying, score, status, order = match.groups()
    if not qualifying:
        separate = _consume(clauses, rf"(?:only include|include only|keep only) @entity {eligibility}")
        minimum, qualifying = separate.groups()
    require(status == qualifying)
    if status == "failed":
        # A complement must be defined by the request, never inferred from status names.
        definition = _consume(
            clauses,
            rf"(?:treat|count) (?:every|each) (?:{_family(r)}|status) "
            r"except (@s\d+) as a failure",
        )
        test = ["not", atom(definition[1], r)]
    else:
        test = atom(status, r)
    size = _ordinal(clauses, _desc(order))
    pay = _consume(
        clauses,
        _REQUEST + _TERM + r" (?:on|for|from|of) (all|@s\d+|failed) @event "
        rf"for (?:those|the selected|the winning) @entity (?:at|in|within) "
        rf"(?:each @{axis}|that @{axis}|the same @{axis}|the @{axis} that selected them)",
    )
    require(not clauses and (pay[2] != "failed" or status == "failed"))
    if pay[2] == status:
        condition = test
    else:
        condition = None if pay[2] == "all" else atom(pay[2], r)
    minimum = int(minimum or 1)
    summary = {
        "v1": ["sum", "v0"],
        "v2": ["sum", "v6" if condition else pay[1][1:]],
        "v3": ["count_if", test],
    }
    values = {"v0": ["if", test, score[1:], 0]}
    if condition:
        values["v6"] = ["if", condition, pay[1][1:], 0]
    steps = [
        ["derive", values],
        ["group", [axis, "entity"], summary],
        ["filter", ["ge", "v3", minimum]],
        *_row_cutoff(axis, size, _desc(order)),
    ]
    return pay[1][1:], dict(steps=steps, result=["sum", "v2"])


def _parents(clauses: list[str], axis: str, r: Release) -> tuple[str, dict]:
    """Rank all parents, including inactive ones. Apply money tests after ranking."""
    require(isinstance(r, RelatedRelease) and axis == "region")
    match = re.fullmatch(
        rf"(?:pick|take|select|choose) (?:the )?{_SIZE} @entity with (?:the )?{_EXTREME} "
        + _SCORE
        + r" (?:across|over|on|for) all @event",
        clauses.pop(0),
    )
    if not match:
        raise ValueError("Unknown parent ranking")
    size, direction, score = match.groups()
    tie = _consume(
        clauses,
        r"(?:(?:break ties in favou?r of|favou?r) (lower|higher) @entity ids?(?: in ties)?"
        r"|break ties by (ascending|descending) @entity ids?)"
        rf"(?: and take all @entity if there are fewer than {size})?",
    )
    _consume(
        clauses,
        r"(?:@entity without @event have 0 @units and 0 @cents|"
        r"include @entity with no @event as 0)",
    )
    ascending = tie[1] == "lower" or tie[2] == "ascending"
    steps = _row_cutoff(axis, int(size), _desc(direction), "asc" if ascending else "desc")
    rollup = {"v1": ["sum", score[1:]]}
    if len(clauses) == 2:
        _consume(
            clauses,
            r"across (?:those|the) (?:picks|selected @entity) , "
            + _REQUEST
            + r"(?:overspend|overrun) in @cents",
        )
        _consume(
            clauses,
            r"(?:add|sum) only positive differences between each @entity "
            r"(?:net|signed) @cents and its @budget",
        )
        role = "cents"
        rollup["v2"] = ["sum", "cents"]
        steps.extend([["derive", {"v5": ["sub", "v2", "budget"]}], ["filter", ["gt", "v5", 0]]])
        result = ["sum", "v5"]
    else:
        pay = _consume(clauses, _REQUEST + _TERM + r" for (?:those|the selected) @entity")
        role = pay[1][1:]
        rollup["v2"] = ["sum", role]
        result = ["sum", "v2"]
    require(not clauses)
    return role, dict(grain="parent", before=[], rollup=rollup, steps=steps, result=result)


def propose(question: str, release: Release) -> dict | None:
    """Require one complete ranking, a bound grain and a single requested result."""
    try:
        require(type(question) is str and 0 < len(question) <= 1500)
        r = _checked(release)
        q = _normalized(question)
        text = link(q, r)
        prefix = _PREFIX.match(text)
        if not prefix:
            return None
        axis = _AXIS[prefix[1]]
        clauses = _clauses(text[prefix.end() :])
        selected = (
            _ranked
            if clauses[0].startswith("rank ")
            else _daily
            if re.search(r" (?:daily|per day) totals? of ", clauses[0])
            else _parents
        )
        report, plan = selected(clauses, axis, r)
        if isinstance(r, RelatedRelease):
            plan.setdefault("grain", "detail")
        validate_filters(plan, r)
        require(_consistent(q, plan, r))
        return dict(report=report, typed=plan)
    except _ERRORS:
        return None
