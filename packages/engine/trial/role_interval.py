"""Verify calendar fields against complete linked clauses before compiling a proposal."""

import re

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial import relation_time as calendar
from trial.field_interval import _FIELDS, _offset
from trial.field_predicates import condition, parse_scalar
from trial.semantic_terms import atom
from trial.semantic_time import _DATE, _EVENT, _FIRST, _predicate

_OWNER = r"(?:(?:each|that|the same) @entity|their|its)"
_OPEN = rf"(?:(?:{_OWNER}|the @entity|the|that|this) )?@opened"
_CUTOFF = (
    r"(?:(?:use|consider|include) only @event on or after|"
    r"(?:ignore|exclude|disregard) (?:all )?(?:@event|activity) (?:dated )?before) " + _OPEN
)
_ANYWHERE = r"anywhere|(?:at|in) any @area|(?:in|across|at) all @area"
_OPEN_TEST = ["ge", "day", "opened"]
_DATE_REF = rf"(?:that|this) (?:@event )?{_DATE}"


def _key(node):
    """Conjunctions and disjunctions commute, but tests cannot move between roles."""
    if not isinstance(node, list):
        return node
    op, *args = node
    if op in ("and", "or"):
        return (op, *sorted((_key(arg) for arg in args), key=repr))
    if args == ["opened", "day"] and op in ("le", "lt", "ge", "gt"):
        return ({"le": "ge", "ge": "le", "lt": "gt", "gt": "lt"}[op], "day", "opened")
    return (op, *map(_key, args))


def _read(expression: str, release: Release):
    return _key(condition(parse_scalar(expression), release)) if expression else None


def _anchor(
    c: calendar._Cursor, release: Release, local: bool, subject: bool = False
) -> tuple[str, list | None, bool]:
    c.pop(rf"(?:the )?{_DATE} of")
    owner = c.pop(_OWNER)
    if not owner:
        c.pop("the")
    if c.pop("@opened"):
        require(isinstance(release, RelatedRelease))
        order, event = "", None
    else:
        order = c.need(calendar._ORDINAL)
        dated = c.pop(_DATE)
        c.pop("recorded")
        name = c.need(_EVENT)
        require(bool(re.search(r"@s\d+\b", name)))
        event = _predicate(name, release)
        if dated:
            c.need(r"(?:was )?(?:recorded|logged|observed|occurred)")
        else:
            require(name.startswith("@"))
            c.pop(_DATE)
        c.pop(_ANYWHERE)
    suffix = c.pop(r"(?:for|of|by) (?:each|that|the same) @entity")
    cutoff = bool(c.pop("on or after " + _OPEN))
    owned = "@entity" in owner or bool(suffix)
    require(local or owned or (subject and bool(owner or event is None or cutoff)))
    return order, event, cutoff


def _distance(c: calendar._Cursor, antecedent: bool = False) -> tuple[bool, int, int | None]:
    """Read positive day distances first. Mirror the whole range for 'before'."""
    if antecedent:
        days = c.pop(
            r"(?:on any of|within|in|during) the (?:next|previous|following) \d+ (?:calendar )?days?"
        )
        if days:
            number = re.search(r"\d+ .*", days)
            if number is None:
                raise ValueError("Unbound day range")
            _, n = calendar._distance(number[0])
            return "previous" not in days, 1, n
    relative = c.pop(rf"on (?:an? )?(?:strictly )?(?:earlier|later) {_DATE}")
    if relative:
        after, lo, hi = "later" in relative, 1, None
        if not c.pop("than"):
            require(antecedent)
            return after, lo, hi
    elif c.pop(rf"on (?:the )?same {_DATE} as"):
        after, lo, hi = True, 0, 0
    else:
        c.pop(rf"on (?:an? )?{_DATE}s?")
        exclusive = c.pop(r"strictly(?= \d+ to \d+ )")
        offset = c.pop(calendar._OFFSET)
        if offset:
            lo, hi = calendar._distance(offset)
            if exclusive or c.pop("exclusive"):
                require(bool(re.match(r"\d+ (?:to|through) ", offset)) and not offset.endswith("inclusive"))
                if hi is None or hi - lo < 2:
                    raise ValueError("Empty open interval")
                lo, hi = lo + 1, hi - 1
            if antecedent and (direct := c.pop("earlier(?! than)|later(?! than)")):
                return direct == "later", lo, hi
        else:
            qualifier = c.pop("strictly|on or")
            lo, hi = int(qualifier != "on or"), None
        after = c.need(calendar._DIRECTION) in ("after", "later than", "following")
    if antecedent:
        c.need(_DATE_REF)
    return after, lo, hi


def _target(c: calendar._Cursor, release: Release) -> list:
    event = r"(?:an? )?@s\d+(?: @event)?"
    choice = c.pop(rf"(?:either )?{event}(?: or {event}){{1,7}}")
    if choice:
        return ["or", *(atom(name, release) for name in re.findall(r"@s\d+", choice))]
    return _predicate(c.need(_EVENT), release)


def _bounds(after: bool, lo: int, hi: int | None) -> tuple[int | None, int | None]:
    return (lo, hi) if after else (-hi if hi is not None else None, -lo)


def _roles(
    c: calendar._Cursor, release: Release, report: str, shared: bool
) -> tuple[calendar._Bound, list, str, bool, bool]:
    local = bool(c.pop(r"(?:for|within) each @entity"))
    prerequisite = None
    if local:
        if c.pop("with"):
            c.pop("at least 1")
            if c.pop("remaining"):
                require(shared)
            prerequisite = _predicate(c.need(_EVENT), release)
        c.need(",")
    antecedent = bool(c.pop(r"find|identify|determine|take|use"))
    fronted = not antecedent and bool(
        re.match(rf"(?:{calendar._DIRECTION}|on|strictly|{calendar._OFFSET}) ", c.text)
    )
    distances = _distance(c) if fronted else None
    start = None
    if antecedent or fronted:
        start = _anchor(c, release, local)
        c.need("[.,;]")
        c.pop("then")

    if c.pop("count (?:the |each )?@entity once if"):
        require(report == "entities" and (local or antecedent))
        region = ""
        if c.pop("it was"):
            require(not isinstance(release, RelatedRelease))
    else:
        region, op, n, extreme = calendar._head(c, report, release)
        require((op, n) == ("ge", 1) and not extreme)
    if c.pop("(?:any )?remaining"):
        require(shared)
    target = _target(c, release)
    c.pop(_ANYWHERE)
    c.pop(r"(?:(?:that|which) )?(?:(?:were|was) )?(?:occurred|recorded|logged|fell|took place)")
    target_open = not fronted and bool(c.pop(r"on or after " + _OPEN + r" (?:and|but)"))
    after, lo, hi = distances if distances is not None else _distance(c, antecedent)
    order, anchor, anchor_open = (
        start if start is not None else _anchor(c, release, local, report == "entities")
    )
    require(prerequisite is None or prerequisite == anchor)
    return calendar._Bound(anchor, order, after, lo, hi), target, region, anchor_open, target_open


def _supplements(c, release, bound, target, report):
    """Verify repeated endpoint and interruption references before the generic instructions."""
    excluded = None
    separator = r"(?:[?.,;] (?:and )?|and )"
    if c.pop(rf"{separator}?(?:with no|without|there (?:was|were) no)"):
        excluded = _predicate(c.need(_EVENT), release)
        c.pop(_ANYWHERE)
        if not c.pop(rf"on (?:an?|any) intervening {_DATE}"):
            c.pop(rf"on (?:(?:any|a|the) )?{_DATE}s?")
            c.need("strictly between")
            if not c.pop(rf"(?:those|the) (?:2 )?{_DATE}s"):
                calendar._reference(c, release, bound)
                c.need("and (?:the |that )?qualifying")
                require(_target(c, release) == target)
                c.pop(_DATE)
        allowed = c.pop(rf"{separator}{_EVENT} on (?:either endpoint|both endpoints) (?:is|are) allowed")
        if allowed:
            require(_predicate(allowed, release) == excluded)
    if c.pop(rf"{separator}(?:skip|exclude) @entity (?:without|with no) (?:a )?qualifying"):
        require(_predicate(c.need(_EVENT), release) == bound.event)
    tail = calendar._directions(c, release, [bound], report, target)
    require(tail.exclude is None and not (excluded and tail.intervening))
    return excluded or tail.intervening, tail


def validate(text: str, spec: dict, release: Release) -> None:
    """Accept only the proposed interval with the independently attested roles and bounds."""
    require(type(text) is str and 0 < len(text) <= 2048)
    require(type(spec) is dict and spec.keys() == _FIELDS and all(type(v) is str for v in spec.values()))
    report = spec["report"]
    require(report in ("entities", "rows", "units", "cents"))
    require(spec["which"] in ("first", "last"))
    if re.search(rf"(?:^| )(?:{_ANYWHERE})(?: |$)", text):
        require(not re.search(r"@a\d+", text))
    suffix = re.search(rf" [.,;?] {_CUTOFF}(?: [.;?])?$", text)
    c = calendar._Cursor(calendar._intervals(text[: suffix.start()] if suffix else text))
    shared = bool(suffix)
    if c.pop(_CUTOFF):
        shared = True
        c.need("[.,;]")
    bound, target, region, anchor_open, target_open = _roles(c, release, report, shared)
    lower, upper = _bounds(bound.after, bound.low, bound.high)
    require((_offset(spec["lower"]), _offset(spec["upper"])) == (lower, upper))
    excluded, tail = _supplements(c, release, bound, target, report)
    require(not tail.all_areas or not re.search(r"@a\d+", text))
    require(_read(spec["exclude"], release) == _key(excluded))

    # A cutoff before the window changes which event is first or last. A
    # target-only constraint cannot be promoted there. When the anchor is
    # constrained and all targets follow it, every intervening day qualifies.
    anchor = bound.event
    anchor_open |= tail.cutoff
    if anchor_open or target_open or shared:
        require(isinstance(release, RelatedRelease) and anchor is not None)
    scope = atom(region, release) if region else None
    restricted = ["and", scope, _OPEN_TEST] if scope else _OPEN_TEST
    actual = _read(spec["scope"], release)
    if shared or (anchor_open and (target_open or (bound.after and actual == _key(restricted)))):
        require(actual == _key(restricted))
    else:
        require(actual == _key(scope))
        if anchor_open:
            anchor = ["and", anchor, _OPEN_TEST]
        if target_open:
            target = ["and", target, _OPEN_TEST]
    require(_read(spec["target"], release) == _key(target))
    if anchor is None:
        require(spec["anchor"] == "opened")
    else:
        require(spec["which"] == ("first" if bound.order in _FIRST else "last"))
        require(_read(spec["anchor"], release) == _key(anchor))
