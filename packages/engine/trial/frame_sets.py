"""Propose a scalar over two independently qualified event populations.

Use event counts for membership, even when amounts can cancel. Only add
amounts or counts when a bound status or area proves disjointness. An
entity can occur in either or both populations and still counts once.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.clause_program import prepare, widened
from trial.portable_admission import eligible, screen
from trial.relation_path import _ERRORS, _consistent
from trial.relation_terms import link
from trial.role_path import _normalized
from trial.semantic_terms import _name, atom

_COUNT = r"(?:count|how many) (?:the )?"
_ENTITIES = re.compile(_COUNT + r"(?:(?:distinct|different|unique) )?@entity (?:had|with|having|saw) ")
_EVENTS = re.compile(_COUNT + r"(?:@event (?:were|are) )?")
_AMOUNT = re.compile(
    r"(sum|add up|total|what (?:was|is)|how many) (?:the )?(?:total |net |signed |combined )?"
    r"(@units|@cents) "
)
_SIDE = re.compile(
    r"(?:an? )?(?:(@flag|documented) )?(@s\d+) @event (?:at|in) (?:the )?(@a\d+)(?: @area)?"
    r"(?: (.+))?"
)
_MERGE = {
    "rows": "count matching events",
    "entities": "count each entity once across both populations",
    "units": "sum signed quantities",
    "cents": "sum signed cents",
}


def _subject(body: str, e: EventRelease, q: str) -> tuple[str, str]:
    if match := _ENTITIES.match(body):
        return "entities", body[match.end() :]
    if match := _AMOUNT.match(body):
        if match[1] == "how many" and match[2] == "@cents":
            # "How many fees" asks for a count, not an amount.
            require(bool(re.match(r"\s*how many (?:total |net |signed |combined )?cents\b", q, re.I)))
        rest = body[match.end() :]
        # A quantity name may be inverted, e.g. litres of water for water_litres.
        qualifier = " ".join(_name(e.fields[4]).split()[:-1])
        if match[2] == "@units" and qualifier:
            rest = rest.removeprefix(f"of {qualifier} ")
        scope = re.match(
            r"(?:(?:were|was) (?:recorded|logged) )?(?:in total )?(?:for|of|from|on|across) ", rest
        )
        if scope is None:
            raise ValueError
        return match[2][1:], rest[scope.end() :]
    if match := _EVENTS.match(body):
        return "rows", body[match.end() :]
    raise ValueError


def _definition(tail: str, e: EventRelease):
    """Ancillary definitions must agree with the release, including whitespace rules."""
    if e.definition == "line":
        require(
            bool(re.fullmatch(r"(?:an? )?@flag (?:means|is) a (?:full )?line containing only hold", tail))
        )
    elif e.definition == "blank":
        require(
            bool(
                re.fullmatch(
                    r"(?:treat|count) (?:an? )?@note as @flag if it is missing , empty or contains only "
                    r"(?:ascii )?spaces (?:or|and) tabs",
                    tail,
                )
            )
        )
    else:
        raise ValueError


@dataclass(frozen=True)
class _Population:
    state: str
    area: str
    flag: bool | None
    referent: str = ""

    def label(self, event: EventRelease) -> str:
        name = event.states[int(self.state[2:])][0]
        area = event.permitted_areas[int(self.area[2:])]
        suffix = "" if self.flag is None else f", {event.flag} is {str(self.flag).lower()}"
        return f"{name} at {area}{suffix}"

    def contribution(self, r: Release, report: str, test) -> list:
        predicate = ["and", atom(self.state, r), atom(self.area, r)]
        if self.flag is not None:
            predicate.append(test if self.flag else ["not", test])
        if report in ("rows", "entities"):
            return ["count_if", predicate]
        return ["sum", ["if", predicate, report, 0]]


def _population(body: str, e: EventRelease, prior: _Population | None = None) -> _Population:
    m = _SIDE.fullmatch(body)
    if m is None:
        raise ValueError
    prefix, state, place, suffix = m.groups()
    require(not (prefix and suffix))
    flag = None
    referent = ""
    if prefix == "@flag":
        flag = True
    elif prefix == "documented":
        require(e.definition == "blank" and e.fields[8] == "undocumented")
        flag = False
    elif suffix:
        if found := re.fullmatch(r"(with|without) ((?:an? )?@flag|1)", suffix):
            if found[2] == "1":
                require(prior is not None and prior.referent == "flag")
            else:
                referent = "flag"
            flag = found[1] == "with"
        elif re.fullmatch(r"with (?:an? )?@note (?:equal to|of exactly) hold", suffix):
            require(e.definition == "marker")
            referent = "marker"
            flag = True
        elif re.fullmatch(r"with (?:any )?other @note , including (?:a missing 1|missing @note)", suffix):
            require(e.definition == "marker" and prior is not None and prior.referent == "marker")
            flag = False
        else:
            raise ValueError
    return _Population(state, place, flag, referent)


def _plan(r: Release, report: str, a: _Population, b: _Population, test) -> dict:
    require((a.state, a.area) != (b.state, b.area))
    require((a.flag is None) == (b.flag is None))
    groups = dict(v0=a.contribution(r, report, test), v1=b.contribution(r, report, test))
    steps = [["group", ["entity"], groups], ["derive", dict(v2=["add", "v0", "v1"])]]
    result = ["sum", "v2"]
    if report == "entities":
        steps.append(["filter", ["gt", "v2", 0]])
        result = ["distinct", "entity"]
    plan: dict = dict(steps=steps, result=result)
    if isinstance(r, RelatedRelease):
        plan["grain"] = "detail"
    return plan


def options(question: str, release: Release) -> list[dict]:
    try:
        r = _checked(release)
        require(type(question) is str and 0 < len(question) <= 1500 and eligible(question, r))
        e = r.detail if isinstance(r, RelatedRelease) else r
        q = _normalized(question)
        # Linker folds literals and spells 'one' as 1. Neither conversion
        # can supply an exact marker or turn a numeric bound into a pronoun.
        require(not re.search(r"\d", q))
        text = link(q, r)
        literals = re.findall(r"\b(?i:only|equal\s+to|exactly)\s+HOLD\b", q)
        require(text.split().count("hold") == len(literals))
        require(len(text.split()) <= 160)
        main, *tails = re.split(r" [?.;] ", text.removesuffix(" ?").removesuffix(" ."))
        require(len(tails) <= 1)
        report, body = _subject(main, e, q)
        if tails:
            require("@flag" in body)
            _definition(tails[0], e)
        left, connector, right = re.split(r" (or|and) ", body)
        require(connector == "or" or report in ("units", "cents") and not left.startswith("either "))
        first = _population(left.removeprefix("either "), e)
        second = _population(right, e, first)
        condition = (
            ["if", ["null", "note"], e.definition in ("blank", "absent"), "flag"]
            if "@note" in text
            else "flag"
        )
        plan = _plan(r, report, first, second, condition)
        require(_consistent(q, plan, r))
        prepare(plan, r)
        require(screen(widened(plan, r), r) is None)
        roles = dict(first=first.label(e), second=second.label(e), combine=_MERGE[report])
        return [dict(report=report, typed=plan, roles=roles)]
    except _ERRORS:
        return []
