"""Compose scoped calendar relations over canonical release terms."""

from __future__ import annotations

import re
from dataclasses import dataclass

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.semantic_terms import atom
from trial.semantic_time import _DATE, _EVENT, _FIRST, _ORDER, _predicate

_RESULT = {
    "rows": ["count"],
    "entities": ["distinct", "entity"],
    "days": ["distinct", "day"],
    "areas": ["distinct", "area"],
    "units": ["sum", "units"],
    "cents": ["sum", "cents"],
    "parent": ["sum", "budget"],
}
_OWNER = r"their|its|(?:each|that|the same|the) @entity"
_ORDINAL = _ORDER + "|most recent"
_DIRECTION = r"after|before|earlier than|later than|prior to|following"
_CALENDAR = rf"(?:use|compare) (?:only )?{_DATE}s(?: only)?"
_EXCLUSIVE = r"(?:exclude|ignore|do not count) same day @event"
_CUTOFF = (
    r"(?:(?:ignore|exclude|disregard) (?:all )?(?:activity|@event) before|"
    r"(?:use|consider) only @event on or after) (?:the |their |its )?@opened"
)
_SELECT = r"when (?:identifying|finding|determining)|to (?:identify|find|determine)"
_ZERO = r"(?:return|returning|use|report|give) 0"
_EMPTY = (
    r"(?:if|when) (?:none qualify|none match|none do|there (?:are|were) none|no (?:@event|@entity) qualify)"
)
_OFFSET = (
    r"(?:(exactly|within|at least|at most|no more than|more than|less than|fewer than) )?"
    r"(\d+)(?: (?:through|to) (\d+))? (?:calendar )?days?(?: inclusive)?"
)


@dataclass
class _Cursor:
    """Consume only complete phrases at the current position. Never search past a modifier."""

    text: str

    def pop(self, phrase: str) -> str:
        m = re.match(rf"(?:{phrase})(?: |$)", self.text)
        if not m:
            return ""
        self.text = self.text[m.end() :]
        return m[0].rstrip()

    def need(self, phrase: str) -> str:
        value = self.pop(phrase)
        require(bool(value))
        return value

    def more(self) -> bool:
        if not self.text:
            return False
        separator = self.need(r"[?.,;](?: and)?|and")
        require(bool(self.text) or separator in (".", "?", ";"))
        return bool(self.text)


@dataclass
class _Bound:
    event: list | None  # None denotes the parent opening date.
    order: str
    after: bool
    low: int
    high: int | None

    def tests(self, outputs: dict, position: str = "day") -> list:
        key = "opened"
        if self.event is not None:
            key = f"v{len(outputs)}"
            if not self.order and self.high is not None:
                # Many witnesses still contribute only one matching target row.
                a, b = (-self.high, -self.low) if self.after else (self.low, self.high)
                outputs[key] = ["range", a, b, ["count_if", self.event]]
                return [["gt", key, 0]]
            first = self.order in _FIRST if self.order else self.after
            outputs[key] = ["min" if first else "max", ["if", self.event, "day"]]
        if self.high is None and self.low <= 1:
            ops = ("ge", "gt") if self.after else ("le", "lt")
            return [[ops[self.low], position, key]]
        gap = ["days", key, position] if self.after else ["days", position, key]
        return _gap(gap, self.low, self.high)


def _gap(gap: list, low: int, high: int | None) -> list:
    if low == high:
        return [["eq", gap, low]]
    tests = [["ge", gap, low]]
    if high is not None:
        tests.append(["le", gap, high])
    return tests


def _intervals(text: str) -> str:
    """Canonicalize units with their operators. Retain every number and comparison."""
    unit = r"(?:calendar )?days?"
    for pair in (
        r"between (\d+) and (\d+)",
        r"from (\d+) (?:to|through) (\d+)",
        rf"at least (\d+)(?: {unit})? (?:but|and) (?:at most|no more than) (\d+)",
    ):
        text = re.sub(rf"\b{pair} (?={unit}\b)", r"\1 to \2 ", text)
    text = re.sub(rf"\b(\d+) or more (?={unit}\b)", r"at least \1 ", text)
    text = re.sub(
        rf"\b(?:in|within|during) the (?:first )?(\d+ {unit})(?: immediately)? (?=after|following)",
        r"within \1 ",
        text,
    )
    return re.sub(
        rf"\b(?:on )?the (?:next (?={_DATE} after)|previous (?={_DATE} before))?"
        rf"{_DATE} (?:immediately )?(?=after|before)",
        "1 day ",
        text,
    )


def _distance(offset: str) -> tuple[int, int | None]:
    match = re.fullmatch(_OFFSET, offset)
    if not match:
        raise ValueError("Invalid calendar offset")
    op, n, upper = match.groups()
    require(not (op and upper))
    low, high = int(n), int(upper or n)
    require(1 <= low <= high <= 3660)
    if op in ("at least", "more than"):
        require(low < 3660 or op == "at least")
        return low + int(op == "more than"), None
    if op in ("within", "at most", "no more than", "less than", "fewer than"):
        high -= int(op in ("less than", "fewer than"))
        require(high >= 1)
        low = 1
    return low, high


def _bound(c: _Cursor, release: Release, scoped: bool, calendar: bool) -> _Bound:
    same = c.pop(rf"on (?:the )?same {_DATE} as")
    relative = c.pop(rf"on (?:an? )?(?:strictly )?(?:earlier|later) {_DATE} than") if not same else ""
    if same or relative:
        calendar = True
        after = "earlier" not in relative
        low, high = (0, 0) if same else (1, None)
    else:
        offset = c.pop(_OFFSET)
        qualifier = "" if offset else c.pop(r"on or|strictly")
        if offset:
            low, high = _distance(offset)
            calendar = True
        else:
            low, high = int(qualifier != "on or"), None
        if not offset and not qualifier and c.pop("on"):
            low, high = 0, 0
            after = True
        else:
            after = c.need(_DIRECTION) in ("after", "later than", "following")
    date = c.pop(rf"(?:the )?{_DATE} of")
    owner = c.pop(_OWNER)
    if not owner:
        c.pop("the")
    opened = c.pop("@opened")
    if opened:
        require(isinstance(release, RelatedRelease))
        event, order = None, ""
        owner = owner or c.pop(rf"of (?:{_OWNER})")
    else:
        order = c.pop(_ORDINAL)
        c.pop("recorded")
        source = c.need(_EVENT)
        require(not source.startswith("any "))
        event = _predicate(source, release)
        suffix = c.pop(_DATE)
        require(bool(calendar or date or suffix))
        owner = owner or c.pop(r"(?:for|of|by) (?:each|that|the same) @entity")
    require(bool(scoped or owner or opened))
    return _Bound(event, order, after, low, high)


def _head(c: _Cursor, report: str, release: Release) -> tuple[str, str, int, str]:
    """Read the requested scalar and any event cardinality per entity."""
    if report in ("units", "cents", "parent"):
        c.need(r"how many|how much|what (?:is|was)|sum|total|add up|calculate|compute")
        c.pop(r"the")
        c.pop(r"sum of|combined|overall")
        c.pop(r"the")
        c.pop(r"total|net|signed")
        c.need("@budget" if report == "parent" else "@" + report)
        c.pop("in total")
        c.need("of|from|on|for|across")
    else:
        if report == "days":
            c.pop("on")
        c.need(r"how many|count|what (?:is|was) the (?:number|count) of")
        c.pop("the")
        if report != "rows":
            c.pop("unique|different|distinct")
    region, op, n = "", "ge", 1
    if report in ("entities", "parent"):
        region = c.pop(r"@r\d+")
        c.need("@entity")
        region = region or c.pop(r"in @r\d+").removeprefix("in ")
        if c.pop("whose"):
            return region, op, n, c.need(_ORDINAL)
    elif report == "areas":
        c.need("@area")
    elif report == "days":
        c.need(_DATE + "s")
    if report in ("entities", "parent", "areas", "days"):
        c.pop("that|which|who")
        if not c.pop("had|have|recorded|experienced|with|having|saw|did"):
            require(report == "entities" and not isinstance(release, RelatedRelease))
            c.need(r"were(?= @s\d+ )")
        if report in ("entities", "parent"):
            if c.pop("no"):
                op, n = "eq", 0
            elif count := c.pop(r"(?:at least|exactly|more than) \d+"):
                n = int(count.split()[-1])
                require(1 <= n < 2**63 - 1)
                op = "eq" if count.startswith("exactly") else "ge"
                n += int(count.startswith("more"))
        else:
            c.pop("at least 1")
    return region, op, n, ""


def _reference(c: _Cursor, release: Release, anchor: _Bound) -> None:
    """A repeated milestone must denote the same order and the same filtered event."""
    c.pop("the|that|their|its")
    if anchor.event is None:
        c.need("@opened")
        return
    order = c.need(_ORDINAL)
    require(bool(anchor.order) and (order in _FIRST) == (anchor.order in _FIRST))
    require(_predicate(c.need(_EVENT), release) == anchor.event)
    c.pop(_DATE)


def _intervening(c: _Cursor, release: Release, anchor: _Bound, target: list) -> list:
    require(bool(anchor.order) or anchor.event is None)
    block = _predicate(c.need(_EVENT), release)
    if not c.pop(rf"on (?:an?|any) intervening {_DATE}"):
        c.pop(rf"on (?:(?:any|a) )?{_DATE}s?")
        c.need("strictly between")
        if not c.pop(rf"(?:those|the two|the 2) {_DATE}s"):
            _reference(c, release, anchor)
            c.need("and (?:the |that )?qualifying")
            require(_predicate(c.need(_EVENT), release) == target)
            c.need(_DATE)
    return block


@dataclass
class _Instructions:
    exclude: list | None = None
    require_anchor: bool = False
    intervening: list | None = None
    cutoff: bool = False
    all_areas: bool = False


def _directions(
    c: _Cursor, release: Release, bounds: list[_Bound], report: str, target: list
) -> _Instructions:
    rules = _Instructions()
    once = {
        "parent": "@entity",
        "entities": "@entity",
        "areas": "@area",
        "days": _DATE,
    }.get(report, "@event")
    while c.more():
        if c.pop(_CALENDAR):
            continue
        if c.pop(r"(?:consider|use|include) (?:all )?@event (?:at|in|across) all @area"):
            rules.all_areas = True
            continue
        if c.pop(r"with no|without"):
            require(len(bounds) == 1 and rules.intervening is None)
            rules.intervening = _intervening(c, release, bounds[0], target)
            continue
        first = c.pop(_CUTOFF)
        if first or c.pop(_SELECT):
            require(isinstance(release, RelatedRelease) and not rules.cutoff)
            (milestone,) = [b for b in bounds if b.event is not None]
            if first:
                c.need(_SELECT)
            _reference(c, release, milestone)
            if not first:
                c.pop(",")
                c.need(_CUTOFF)
            rules.cutoff = True
            continue
        if c.pop(_EXCLUSIVE):
            require(len(bounds) == 1 and bounds[0].low > 0)
            continue
        if c.pop(rf"count(?:ing)? each (?:qualifying )?{once} (?:only |at most )?once"):
            c.pop(r"(?:, )?even if (?:several|multiple) @event qualify")
            continue
        if c.pop(rf"{_ZERO} {_EMPTY}|{_EMPTY} (?:, )?{_ZERO}"):
            continue
        if c.pop(r"require both (?:milestones|dates)"):
            require(len(bounds) == 2)
            continue
        c.need(r"(?:exclude|excluding|skip|skipping) @entity")
        missing = c.pop("without|with no")
        if not missing:
            c.need("with")
        event = _predicate(c.need(_EVENT), release)
        if missing:
            require(any(event == b.event for b in bounds))
            rules.require_anchor = True
        else:
            require(rules.exclude is None)
            rules.exclude = event
    return rules


def _target(c: _Cursor, release: Release) -> list:
    choice = c.pop(r"(?:an? )?@s\d+(?: or @s\d+){1,7}(?: @event)?")
    if choice:
        return ["or", *(atom(s, release) for s in re.findall(r"@s\d+", choice))]
    return _predicate(c.need(_EVENT), release)


def _disjoint(a: list, b: list) -> bool:
    """An unordered same-day witness could otherwise be the target itself."""
    left = a[1:] if a[0] == "and" else [a]
    right = b[1:] if b[0] == "and" else [b]
    return any(x[0] == "eq" and x[:2] == y[:2] and x[2] != y[2] for x in left for y in right)


def _adjacent(c: _Cursor, release: Release, target: list, region_filter: list) -> dict:
    """Keep original multiplicity. Neighbours are active dates, never consecutive detail rows."""
    c.need("did|had|for which")
    c.need(_OWNER)
    direction = c.need("next|previous")
    forward = direction == "next"
    c.need(rf"{_DATE} (?:of|with) @event|(?:active|observed) {_DATE}")
    c.pop("fall|fell|was|occurred")
    if c.pop("within the (?:following|next)" if forward else "within the (?:previous|preceding)"):
        distance = "within " + c.need(r"\d+ (?:calendar )?days?")
    else:
        distance = c.need(_OFFSET)
    low, high = _distance(distance)
    c.pop("later" if forward else "earlier")
    c.need(r"(?:, )?(?:with|and)")
    quantifier = c.need(r"every|all|at least 1|some|no")
    every = quantifier in ("every", "all")
    labelled = "" if every else c.pop(r"@s\d+")
    c.need("@event")
    c.pop(r"(?:at|for|by) (?:that|the same) @entity")
    c.need(rf"on (?:that|the) (?:{direction} )?{_DATE}")
    if not labelled:
        c.need(r"(?:(?:was|were) )?marked|was|were")
        labelled = c.need(r"@s\d+")
    peer = atom(labelled, release)
    while c.more():
        if c.pop("count each(?: (?:original|qualifying))?"):
            require(_predicate(c.need(_EVENT), release) == target)
            c.need("separately|once|only once")
        elif c.pop("exclude any with no"):
            c.need("later" if forward else "earlier")
            c.need(r"@event (?:at|for) (?:that|the|the same) @entity")
        else:
            c.need(rf"{_ZERO} {_EMPTY}|{_EMPTY} (?:, )?{_ZERO}")
    move = "lead" if forward else "lag"
    gap = ["days", "day", "v2"] if forward else ["days", "v2", "day"]
    # Grouping by active day guarantees a positive gap when a neighbour exists.
    tests = [["le", gap, high]] if low == 1 and high is not None else _gap(gap, low, high)
    tests.append(["eq" if every or quantifier == "no" else "gt", "v3", 0])
    daily = {"v0": ["count_if", target], "v1": ["count_if", ["not", peer] if every else peer]}
    nearby = {"v2": [move, "day", 1], "v3": [move, "v1", 1]}
    steps = [
        *region_filter,
        ["group", ["entity", "day"], daily],
        ["window", ["entity"], nearby],
        ["filter", ["and", *tests]],
    ]
    plan: dict = {"steps": steps, "result": ["sum", "v0"]}
    if isinstance(release, RelatedRelease):
        plan["grain"] = "detail"
    return plan


def _build(text: str, release: Release, report: str) -> dict:
    c = _Cursor(_intervals(text))
    scope = c.pop(r"(?:for|among|across) (?:@r\d+ @entity|@entity in @r\d+) ,")
    scoped = report in ("entities", "parent")
    bounds = []
    if re.match(rf"(?:{_DIRECTION}|on or|strictly|within|exactly|at least|\d+) ", c.text):
        bounds.append(_bound(c, release, False, False))
        c.need(",")
    fronted = report == "rows" and not bounds and c.pop("for")
    region, op, n, extreme = _head(c, report, release)
    if scope:
        require(not region)
        region = re.findall(r"@r\d+", scope)[0]
    region_filter = [["filter", atom(region, release)]] if region else []
    target = _target(c, release)
    if fronted or (report == "rows" and not bounds and c.text.startswith(("did ", "had ", "for which "))):
        return _adjacent(c, release, target, region_filter)
    if scoped and not extreme and (op, n) == ("ge", 1):
        c.pop("at least once")
    if extreme:
        c.need(r"was recorded|was|fell|occurred|took place")
    else:
        c.pop(r"(?:(?:that|which) )?(?:(?:were|was) )?(?:occur|occurred|recorded|logged|fell|took place)")
    if not bounds:
        calendar = bool(c.pop(rf"on (?:an? )?{_DATE}s?"))
        calendar |= bool(re.search(rf" [?.;,] (?:{_CALENDAR}|{_EXCLUSIVE})(?: |$)", c.text))
        bounds.append(_bound(c, release, scoped, calendar))
        if c.pop(r"(?:and|but)(?! (?:count|return|exclude|require))"):
            bounds.append(_bound(c, release, scoped, calendar))
            require(bounds[0].after != bounds[1].after)
    rules = _directions(c, release, bounds, report, target)
    require(not rules.all_areas or not re.search(r"@a\d+", text))
    steps = []
    if rules.cutoff:
        require(report != "parent")
        opening = _Bound(None, "", True, 0, None)
        cutoff = ["ge", "day", "opened"]
        # Move the cutoff before the window only when every other consumer shares it.
        if opening in bounds and not (extreme or rules.exclude or n == 0):
            steps.append(["filter", cutoff])
            bounds.remove(opening)
        else:
            (milestone,) = [b for b in bounds if b.event is not None]
            milestone.event = ["and", milestone.event, cutoff]
    result = _RESULT[report].copy()
    endpoint = ["min" if extreme in _FIRST else "max", ["if", target, "day"]]
    if (report == "parent" or n == 0) and len(bounds) == 1 and bounds[0].event is None:
        # Parent fields are visible only after rollup. An unbounded existential
        # comparison needs just the latest (after) or earliest (before) match.
        bound = bounds[0]
        require(not rules.exclude and not rules.intervening and (op, n) in (("ge", 1), ("eq", 0)))
        if not extreme:
            require(bound.high is None)
            endpoint[0] = "max" if bound.after else "min"
        predicates = bound.tests({}, "v0")
        test = predicates[0] if len(predicates) == 1 else ["and", *predicates]
        if n == 0:
            test = ["or", ["null", "v0"], ["not", test]]
        return {
            "grain": "parent",
            "rollup": {"v0": endpoint},
            "steps": [*region_filter, ["filter", test]],
            "result": result,
        }
    outputs: dict = {}
    tests = ["and", target]
    for bound in bounds:
        if bound.low == 0 and not bound.order and bound.event:
            require(_disjoint(target, bound.event))
        tests.extend(bound.tests(outputs))
    if extreme:
        key = f"v{len(outputs)}"
        outputs[key] = endpoint
        tests.append(["eq", ["days", key, "day"], 0])
    if rules.exclude:
        key = f"v{len(outputs)}"
        outputs[key] = ["count_if", rules.exclude]
        tests.append(["eq", key, 0])
    if outputs:
        steps.append(["window", ["entity"], outputs])
    index = len(outputs)
    if rules.intervening:
        # Find the nearest obstruction strictly beyond the anchor; a tie at the target is harmless.
        b = bounds[0]
        anchor = "v0" if b.event is not None else "opened"
        obstruction = ["and", rules.intervening, ["gt" if b.after else "lt", "day", anchor]]
        key = f"v{index}"
        steps.append(["window", ["entity"], {key: ["min" if b.after else "max", ["if", obstruction, "day"]]}])
        tests.append(["or", ["null", key], ["le" if b.after else "ge", "day", key]])
        index += 1
    key = f"v{index}"
    if report == "parent":
        require(isinstance(release, RelatedRelease) and n > 0 and all(b.event for b in bounds))
        return {
            "grain": "parent",
            "before": [*steps, ["filter", tests]],
            "rollup": {key: ["count"]},
            "steps": [*region_filter, ["filter", [op, key, n]]],
            "result": result,
        }
    if n == 0:
        # A missing milestone must not masquerade as an empty period.
        require(len(bounds) == 1 and bool(bounds[0].order) and not rules.exclude and rules.require_anchor)
        steps.append(["filter", ["not", ["null", "v0"]]])
        steps.append(["group", ["entity"], {key: ["count_if", tests]}])
    else:
        steps.append(["filter", tests])
        if (op, n) != ("ge", 1):
            steps.append(["group", ["entity"], {key: ["count"]}])
    if (op, n) != ("ge", 1):
        steps.append(["filter", [op, key, n]])
    plan: dict = {"steps": [*region_filter, *steps], "result": result}
    if isinstance(release, RelatedRelease):
        plan["grain"] = "detail"
    return plan


def build(text: str, release: Release, report: str) -> dict | None:
    if report not in _RESULT or len(text) > 2048:
        return None
    try:
        return _build(text, release, report)
    except (ValueError, IndexError):
        return None
