"""Propose a single calendar plan from locally linked event and date mentions."""

import re

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial import relation_time as calendar
from trial import role_interval as roles
from trial.field_interval import interval
from trial.role_rows import clause
from trial.semantic_terms import atom
from trial.semantic_time import _DATE, _EVENT, _FIRST, _predicate

_STATE = r"@s\d+"
_SOURCE = rf"{_STATE} @event"
_SAME = r"(?:that|the same|the) @entity"


def _condition(event: list) -> str:
    """Only released equality predicates and status alternatives can fill these slots."""
    match event:
        case ["eq", "status", ["state", code]]:
            return clause("status", [code])
        case ["eq", "area", ["place", place]]:
            return clause("area", [place])
        case ["or", *parts]:
            require(all(p[:2] == ["eq", "status"] for p in parts))
            return clause("status", [p[2][1] for p in parts])
        case ["and", *parts]:
            return " AND ".join(map(_condition, parts))
        case _:
            raise ValueError("Unsupported calendar condition")


def _scope(text: str) -> tuple[calendar._Cursor, bool]:
    """A detached opening instruction applies to every event. Keep local qualifiers intact."""
    if re.search(rf"(?:^| )(?:{roles._ANYWHERE})(?: |$)", text):
        require(not re.search(r"@a\d+", text))
    text = re.sub(rf"\b(first|last) ever (?={_STATE}\b)", r"\1 ", text)
    text = re.sub(rf"\bthe @entity (?=(?:{calendar._ORDINAL}) )", "that @entity ", text)
    text = re.sub(rf"\b(were {_STATE}) at least once\b", r"\1", text)
    text = re.sub(rf"\band no (?={_EVENT}(?: |$))", "and with no ", text)
    # Only detach an entire instruction. In particular, "when identifying ..."
    # limits the cutoff to the named milestone and must reach the role reader.
    suffix = rf" ([.;?]) {roles._CUTOFF}(?: and(?= (?:skip|exclude) @entity )|(?: [.;?])?$)"
    text, n = re.subn(suffix, r" \1", text)
    c = calendar._Cursor(calendar._intervals(text))
    c.pop(rf"(?:looking )?(?:{roles._ANYWHERE}) ,")
    if c.pop(roles._CUTOFF):
        c.need("[.,;]")
        n += 1
    require(n <= 1)
    return c, bool(n)


def _entities(text: str, r: Release) -> dict:
    c, shared = _scope(text)
    body = c.text
    bound, target, region, anchor_open, target_open = roles._roles(c, r, "entities", shared)
    # A detached cutoff can restrict the history without resolving same-day
    # order. Look for a calendar unit only in the comparison the reader consumed.
    comparison = body.removesuffix(c.text)
    require(bool({"day", "days", "date", "dates", "@opened"}.intersection(comparison.split())))
    # A restatement of the existential test must refer to the same target.
    witness = re.search(
        rf"(?:^| )[?.;] any qualifying ({_EVENT}) (?:is enough|suffices) to count (?:the |that )?@entity"
        r"(?: [.?])?$",
        c.text,
    )
    if witness:
        require(_predicate(witness[1], r) == target)
        c.text = c.text[: witness.start()]
    block, tail = roles._supplements(c, r, bound, target, "entities")
    require(not tail.all_areas or not re.search(r"@a\d+", text))
    lower, upper = roles._bounds(bound.after, bound.low, bound.high)
    scope = [clause("region", [atom(region, r)[2][1]])] if region else []
    anchor = _condition(bound.event) if bound.event is not None else "opened"
    match = _condition(target)
    anchor_open |= tail.cutoff
    if shared or anchor_open or target_open:
        require(isinstance(r, RelatedRelease) and bound.event is not None)
        if shared or (anchor_open and target_open):
            scope.append("day >= opened")
        elif anchor_open:
            anchor += " AND day >= opened"
        else:
            match += " AND day >= opened"
    return interval(
        r,
        dict(
            report="entities",
            scope=" AND ".join(scope),
            anchor=anchor,
            target=match,
            which="first" if not bound.order or bound.order in _FIRST else "last",
            lower="" if lower is None else str(lower),
            upper="" if upper is None else str(upper),
            exclude=_condition(block) if block else "",
        ),
    )


def _distance(c: calendar._Cursor, forward: bool) -> tuple[int, int | None]:
    c.text = calendar._intervals(c.text)
    near = "following|next" if forward else "preceding|previous"
    if c.pop(rf"within the (?:{near})"):
        offset = "within " + c.need(r"\d+ (?:calendar )?days?")
    else:
        offset = c.need(calendar._OFFSET)
    c.pop("later" if forward else "earlier")
    if c.pop(r"(?:, )?(?:inclusive|including both endpoints)"):
        require(not offset.endswith("inclusive"))
    return calendar._distance(offset)


def _peer(c: calendar._Cursor, direction: str, r: Release) -> tuple[str, list]:
    c.need(r"(?:, )?(?:with|and)")
    quantifier = c.need("every|all|at least 1|some|no")
    status = c.pop(_STATE)
    c.need("@event")
    c.pop(rf"(?:for|by|at) {_SAME}")
    c.need(rf"(?:on )?(?:that|the) (?:{direction} )?{_DATE}")
    if not status:
        c.need(r"(?:(?:was|were) )?marked|was|were")
        status = c.need(_STATE)
    else:
        require(quantifier not in ("every", "all"))
    return quantifier, atom(status, r)


def _counted(c: calendar._Cursor, source: str, forward: bool) -> None:
    """Extra instructions may confirm multiplicity and missing neighbours only."""
    while c.more():
        if c.pop("count"):
            multiple = bool(c.pop("multiple"))
            if not multiple:
                c.need("each")
                c.pop("original|qualifying")
            c.need(source)
            c.pop("@event")
            if multiple:
                c.need(rf"on (?:the )?same {_DATE}")
            c.need("separately|individually" if multiple else "separately|individually|once|only once")
        elif c.pop("skip|exclude|leave out"):
            if not c.pop("any"):
                c.need(source)
                c.pop("@event")
            c.need("with no|without a")
            c.need("later|subsequent" if forward else "earlier|prior")
            c.need("@event")
            c.pop(_DATE)
            c.pop(rf"(?:at|for|by) {_SAME}")
        else:
            c.need(rf"{calendar._ZERO} {calendar._EMPTY}|{calendar._EMPTY} (?:, )?{calendar._ZERO}")


def _adjacent(text: str, r: Release) -> dict:
    c = calendar._Cursor(text)
    # Bind the nearest active date before reading any restriction on its events.
    direction = ""
    if c.pop("find|identify|determine"):
        c.pop("the")
        direction = c.need("next|previous")
        c.need(_DATE)
        c.need("after each" if direction == "next" else "before each")
        subject = c.need(_SOURCE)
        c.need(rf"when {_SAME} (?:had|recorded) (?:any )?@event")
        c.need("[.;,]")
        c.pop("then")
    else:
        subject = ""
    c.need("for how many|how many|count|what (?:is|was) the number of")
    c.pop("the")
    c.pop("individual")
    source = c.need(_STATE)
    c.need("@event")
    if direction:
        require(subject == source + " @event")
        c.need(rf"if (?:that|this) {_DATE} (?:was|fell)")
    else:
        c.need("for which|did|had")
        c.need(calendar._OWNER)
        direction = c.need("next|previous")
        c.need(rf"{_DATE} (?:of|with) @event|(?:active|observed) {_DATE}")
        c.pop("was|fall|fell|occurred")
    forward = direction == "next"
    low, high = _distance(c, forward)
    quantifier, peer = _peer(c, direction, r)
    _counted(c, source, forward)

    # Count the original rows before grouping. Test a universal by counting
    # counterexamples on the neighbouring date, never by filtering its rows.
    every = quantifier in ("every", "all")
    move = "lead" if forward else "lag"
    gap = ["days", "day", "v2"] if forward else ["days", "v2", "day"]
    tests = [["le", gap, high]] if low == 1 and high is not None else calendar._gap(gap, low, high)
    tests.append(["eq" if every or quantifier == "no" else "gt", "v3", 0])
    daily = {"v0": ["count_if", atom(source, r)], "v1": ["count_if", ["not", peer] if every else peer]}
    nearby = {"v2": [move, "day", 1], "v3": [move, "v1", 1]}
    plan: dict = {
        "steps": [
            ["group", ["entity", "day"], daily],
            ["window", ["entity"], nearby],
            ["filter", ["and", *tests]],
        ],
        "result": ["sum", "v0"],
    }
    if isinstance(r, RelatedRelease):
        plan["grain"] = "detail"
    return plan


def propose(question: str, text: str, r: Release) -> dict | None:
    """Both readers must consume their entire input. No partial interpretation is a candidate."""
    if not 0 < len(question) <= 1500 or not 0 < len(text) <= 2048:
        return None
    plans = []
    for reader in (_entities, _adjacent):
        try:
            plans.append(reader(text, r))
        except (ValueError, IndexError):
            continue
    return plans[0] if len(plans) == 1 else None
