"""Calendar relations over released events. Only complete, supported requests yield a plan."""

from __future__ import annotations

import re

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.semantic_terms import atom

# These are roles from the release. A location inside an event binds only that
# event, whereas a parent region scopes the complete event history.
_EVENT = (
    r"(?:(?:an?|any|some) )?(?:(?:@a\d+|@flag) )?(?:@s\d+(?: @event)?|@event)"
    r"(?: (?:anywhere )?(?:in|at) @a\d+)?(?: (?:with|without) (?:an? )?@flag)?"
)
_DATE = r"(?:calendar )?(?:day|date)"
_OWNER = r"(?:their|its|(?:each|that|the same) @entity(?: s)?|the)"
_FIRST = {"first", "earliest"}
_ORDER = r"first|earliest|last|latest"
_EVENT_ORDER = (
    r"(?:order each @entity @event by|use) (?:increasing )?day then (?:by )?"
    r"increasing @event id(?: for same day (?:events|@event))?"
)
_OFFSET = re.compile(
    r"(?:(exactly|within|at least) )?(\d+)(?: (?:to|through) (\d+))? (?:calendar )?days?(?: inclusive)?"
)
_BOUND = re.compile(
    rf"(?:(.+?) )?(after|before|later than|earlier than) "
    rf"(?:the {_DATE} of )?(?:({_OWNER}) )?(?:({_ORDER}) )?(?:recorded )?"
    rf"({_EVENT})(?: {_DATE})?"
)


def _predicate(event: str, release: Release) -> list:
    parts = re.findall(r"@[sa]\d+|@flag", event)
    if len({s[:2] for s in parts}) != len(parts):
        raise ValueError("Repeated event role")
    predicates = [["eq", "flag", "without" not in event] if s == "@flag" else atom(s, release) for s in parts]
    if not predicates:
        # All released events have a non-null identifier.
        return ["not", ["null", "id"]]
    return predicates[0] if len(predicates) == 1 else ["and", *predicates]


def _tail(text: str, *allowed: str) -> bool:
    """Validate all follow-up directions. A trailing filter cannot be dropped."""
    if not text:
        return True
    zero = (
        r"(?:return|returning|report|use) 0 if (?:none qualify|there (?:are|were) none|"
        r"no (?:@entity|@event) qualify|none do)"
    )
    clauses = re.split(r" (?:[.,;] (?:and )?|and )", text.rstrip(" .;?"))
    return all(any(re.fullmatch(pattern, c) for pattern in (zero, *allowed)) for c in clauses)


def _plan(release: Release, region: str | None, steps: list, result: list) -> dict:
    if region:
        if not isinstance(release, RelatedRelease):
            raise ValueError("Region requires a parent release")
        steps = [["filter", atom(region, release)], *steps]
    plan: dict = {"steps": steps, "result": result}
    if isinstance(release, RelatedRelease):
        plan["grain"] = "detail"
    return plan


def _span(text: str, tail: str, release: Release) -> dict | None:
    """Elapsed days are differences between calendar endpoints, never active-row counts."""
    elapsed = rf"how many {_DATE}s elapsed"
    span = re.fullmatch(
        rf"{elapsed} between (?:the )?(?:earliest|first) and (?:the )?(?:latest|last) ({_EVENT})",
        text,
    )
    if span:
        event = span[1]
        status = re.search(r"@s\d+", event)
        name = f"{status[0]} " if status else ""
        if not _tail(tail, rf"return 0 if there were fewer than 2 distinct {name}{_DATE}s"):
            return None
        steps = [
            ["filter", _predicate(event, release)],
            ["group", [], {"v0": ["min", "day"], "v1": ["max", "day"]}],
        ]
    else:
        pair = re.fullmatch(
            rf"for each @entity , {elapsed} from (?:{_OWNER} )?({_ORDER}) ({_EVENT}) "
            rf"to (?:{_OWNER} )?(?:first|earliest) ({_EVENT}) on a (?:strictly )?later {_DATE}",
            text,
        )
        total = r"(?:report|return|give) the sum of (?:those|the) (?:day counts|differences)"
        if (
            not pair
            or not re.match(total, tail)
            or not _tail(tail, total, rf"(?:skip|skipping) @entity without both {_DATE}s")
        ):
            return None
        op = "min" if pair[1] in _FIRST else "max"
        steps = [
            ["window", ["entity"], {"v0": [op, ["if", _predicate(pair[2], release), "day"]]}],
            ["filter", ["and", _predicate(pair[3], release), ["gt", "day", "v0"]]],
            ["group", ["entity", "v0"], {"v1": ["min", "day"]}],
        ]
    return _plan(release, None, [*steps, ["derive", {"v2": ["days", "v0", "v1"]}]], ["sum", "v2"])


def _from_opening(text: str, tail: str, release: RelatedRelease) -> dict | None:
    """Keep the difference signed and contribute each qualifying parent exactly once."""
    field = re.fullmatch(r"(.+)_(?:day|date)", release.parent_fields[1])
    if not field:
        return None
    opened = re.escape(field[1].replace("_", " ")) + " " + _DATE
    match = re.fullmatch(
        rf"(?:(?:across|for) (?:(@r\d+) )?@entity(?: with ({_EVENT}))? , )?"
        rf"what (?:is|was) the sum of (?:the )?(?:calendar )?day differences between "
        rf"each @entity(?: s)? ({_ORDER}) ({_EVENT}) {_DATE} and (?:its|the) {opened}",
        text,
    )
    if not match:
        return None
    subtract = rf"subtract the {opened} from the (?:@event )?{_DATE}(?: once per @entity)?"
    if not re.match(subtract, tail) or not _tail(
        tail, subtract, r"counting same day service as 0", r"earlier service as negative"
    ):
        return None
    pred = _predicate(match[4], release)
    if match[2] and _predicate(match[2], release) != pred:
        return None
    op = "min" if match[3] in _FIRST else "max"
    steps = [
        ["filter", pred],
        ["group", ["entity", "opened"], {"v0": [op, "day"]}],
        ["derive", {"v1": ["days", "opened", "v0"]}],
    ]
    return _plan(release, match[1], steps, ["sum", "v1"])


def _bound(
    text: str, release: Release, key: str, per_entity: bool, position: str
) -> tuple[list, list, str, bool]:
    match = _BOUND.fullmatch(text)
    if not match:
        raise ValueError("Unsupported milestone")
    offset, relation, owner, order, event = match.groups()
    if not per_entity and (not owner or owner == "the"):
        raise ValueError("Missing subject for the milestone")
    after = relation in ("after", "later than")
    pred = _predicate(event, release)
    agg = "min" if order in _FIRST or (not order and after) else "max"
    anchor = [agg, ["if", pred, position]]
    if offset in (None, "strictly", "on or"):
        op = ("ge" if after else "le") if offset == "on or" else ("gt" if after else "lt")
        return anchor, [[op, position, key]], event, after
    interval = _OFFSET.fullmatch(re.sub(r"^between (\d+) and (\d+) ", r"\1 to \2 ", offset))
    if not interval or (interval[1] and interval[3]) or position != "day":
        raise ValueError("Unsupported calendar interval")
    lo = 1 if interval[1] == "within" else int(interval[2])
    hi = int(interval[3] or interval[2])
    if not 1 <= lo <= hi <= 3660:
        raise ValueError("Invalid calendar bounds")
    gap = ["days", key, "day"] if after else ["days", "day", key]
    if interval[1] == "at least":
        return anchor, [["ge", gap, lo]], event, after
    if not order:
        # Existential windows avoid double counting when several events qualify.
        start, end = (-hi, -lo) if after else (lo, hi)
        return ["range", start, end, ["count_if", pred]], [["gt", key, 0]], event, after
    tests = [["eq", gap, lo]] if lo == hi else [["ge", gap, lo], ["le", gap, hi]]
    return anchor, tests, event, after


def _bounds(text: str) -> list[str]:
    # Between two unspecified milestones can be ambiguous if they happen in
    # reverse order. First and last of the same kind have a definite ordering.
    between = re.fullmatch(
        rf"strictly between ((?:{_OWNER} )?(?:first|earliest) ({_EVENT})) "
        rf"and ((?:{_OWNER} )?(?:last|latest) \2)",
        text,
    )
    if between:
        return ["strictly after " + between[1], "strictly before " + between[3]]
    return re.split(r" and (?=(?:strictly |on or )?(?:after|before) )", text)


def _sequence(text: str, tail: str, release: Release, report: str) -> dict | None:
    if report == "entities":
        head = re.fullmatch(
            r"how many (?:(?:distinct|unique) )?(?:(@r\d+) )?@entity(?: in (@r\d+))? "
            r"(?:had|have|recorded|experienced) (?:at least 1 )?(.+)",
            text,
        )
        if not head or (head[1] and head[2]):
            return None
        region, body, result = head[1] or head[2], head[3], ["distinct", "entity"]
    else:
        prefix = {
            "rows": r"(?:how many|count)",
            "units": r"(?:how many|what (?:was|is) the (?:combined |signed )?total) @units",
            "cents": r"what (?:was|is) the (?:combined )?(?:net|signed|total) @cents",
            "days": rf"on how many (?:distinct )?{_DATE}s did",
            "areas": r"how many (?:distinct )?@area had",
        }.get(report)
        if not prefix:
            return None
        linking = r"(?: in total)? (?:of|from|on|for|across)" if report in ("units", "cents") else ""
        amount = re.fullmatch(rf"(?:for (@r\d+) @entity , )?{prefix}{linking} (.+)", text)
        if not amount:
            return None
        region, body = amount.groups()
        result = {
            "rows": ["count"],
            "days": ["distinct", "day"],
            "areas": ["distinct", "area"],
        }.get(report, ["sum", report])
    target = re.fullmatch(
        rf"({_EVENT})(?: (?:that (?:occurred|were recorded)|recorded|occur))?"
        rf"(?: on (?:a |an )?{_DATE})? (.+)",
        body,
    )
    if not target:
        return None
    bounds = _bounds(target[2])
    if len(bounds) > 2:
        return None
    # Unqualified "after" can mean a later date or the same date with a
    # higher sequence number. Require one explicit, unambiguous time axis.
    tail = tail.replace(" , then ", " then ")
    ordered = bool(re.match(_EVENT_ORDER, tail))
    calendar = bool(re.search(r"\b(?:days?|dates?)\b", body))
    if ordered == calendar:
        return None
    outputs = {}
    conditions = [_predicate(target[1], release)]
    allowed = []
    steps = []
    position = "day"
    if ordered:
        allowed.append(_EVENT_ORDER)
        position = "v0"
        steps.append(["window", ["entity"], {"v0": ["row_by", ["day", "asc"], ["id", "asc"]]}])
    if report == "entities":
        allowed.append(r"count each @entity (?:only )?once")
    directions = set()
    for i, bound in enumerate(bounds, start=int(ordered)):
        key = f"v{i}"
        value, tests, event, after = _bound(bound, release, key, report == "entities", position)
        if after in directions:
            return None
        directions.add(after)
        outputs[key] = value
        conditions.extend(tests)
        event = re.sub(r"^(?:an?|any|some) ", "", event)
        allowed.append(r"exclude @entity with no " + re.escape(event))
    if len(bounds) == 2:
        allowed.append(r"require both (?:milestones|dates)")
    if not _tail(tail, *allowed):
        return None
    steps.extend([["window", ["entity"], outputs], ["filter", ["and", *conditions]]])
    return _plan(release, region, steps, result)


def build(text: str, release: Release, report: str) -> dict | None:
    """Translate canonical terms into a bounded, typed plan or decline an incomplete match."""
    if len(text) > 2048:
        return None
    question, *rest = re.split(r" [?.;](?: |$)", text, maxsplit=1)
    tail = rest[0] if rest else ""
    try:
        if report == "days":
            if "elapsed" in question:
                return _span(question, tail, release)
            if isinstance(release, RelatedRelease) and "differences" in question:
                return _from_opening(question, tail, release)
        return _sequence(question, tail, release, report)
    except (ValueError, IndexError):
        return None
