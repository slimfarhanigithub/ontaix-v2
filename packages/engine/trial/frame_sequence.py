"""Bind complete, ordered event clauses to independently scoped temporal operations."""

from __future__ import annotations

import re

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.frame_time import _finish
from trial.portable_admission import eligible
from trial.relation_path import _ERRORS
from trial.relation_terms import link
from trial.role_path import _normalized
from trial.semantic_terms import atom

_COUNT = r"(?:how many|count)(?: the)?(?: distinct| unique| different)? "
_EVENT = r"@s\d+(?: @event)?(?: (?:at|in) (?:the )?@a\d+(?: @area)?)?"
_TOMORROW = r"on (?:the )?(?:next|following) (?:calendar )?day"
_FIRST = r"(?:the |its |their )?(?:first|earliest) "


def _match(pattern: str, text: str) -> re.Match[str]:
    found = re.fullmatch(pattern, text)
    if found is None:
        raise ValueError
    return found


def _event(phrase: str, r: Release) -> list:
    status = atom(phrase.split()[0], r)
    site = re.search(r"@a\d+", phrase)
    return ["and", status, atom(site[0], r)] if site else status


def _presence(phrase: str, r: Release) -> tuple[list, int]:
    m = _match(r"(?:a |an |at least ([1-9]\d{0,6}) )?" + rf"({_EVENT})", phrase)
    return _event(m[2], r), int(m[1] or "1")


def _dates(text: str, r: Release):
    """Lag only after grouping. Consecutive observed dates can be many days apart."""
    first, following = text.split(" followed ")
    head = _match(_COUNT + r"(?:calendar )?(?:dates|days) (?:with|having) (.+?)(?: were| that were)?", first)
    when = _match(rf"(?:{_TOMORROW} by (.+)|by (.+) {_TOMORROW})", following)
    earlier, lower = _presence(head[1], r)
    later, upper = _presence(when[1] or when[2], r)
    plan = dict(
        steps=[
            ["group", ["day"], dict(v0=["count_if", earlier], v1=["count_if", later])],
            ["window", [], dict(v2=["lag", "day", 1], v3=["lag", "v0", 1])],
            ["filter", ["and", ["ge", "v3", lower], ["ge", "v1", upper], ["eq", ["days", "v2", "day"], 1]]],
        ],
        result=["distinct", "day"],
    )
    return _finish(
        r,
        "days",
        plan,
        period="next calendar day",
        group="all entities by date",
        minimum=f"{lower} then {upper}",
    )


def _since_opening(text: str, r: Release):
    """Locate the milestone in the full visible history before checking its offset."""
    require(isinstance(r, RelatedRelease))
    m = _match(
        _COUNT + r"(?:(@r\d+) )?@entity (?:had|have|whose|with)(?: their| the)? "
        rf"(first|last|earliest|latest) ({_EVENT})(?: fell| was| occurred)? "
        r"on (?:the |their |its )?@opened or (?:1 of |in |during )?(?:the )?"
        r"(following|next|previous|preceding) ([1-9]\d{0,4}) (?:calendar )?days?",
        text,
    )
    which = "min" if m[2] in ("first", "earliest") else "max"
    n = int(m[5])
    require(n <= 36600)
    low, high = (0, n) if m[4] in ("following", "next") else (-n, 0)
    scope = [atom(m[1], r)] if m[1] else []
    offset = ["days", "opened", "v0"]
    plan = dict(
        grain="parent",
        rollup=dict(v0=[which, ["if", _event(m[3], r), "day"]]),
        steps=[["filter", ["and", *scope, ["ge", offset, low], ["le", offset, high]]]],
        result=["distinct", "entity"],
    )
    return _finish(
        r,
        "entities",
        plan,
        anchor="opening date",
        target=m[2],
        offset=f"{low} to {high} inclusive",
    )


def _start(phrase: str, r: Release) -> list | str:
    """A shortened flag reference needs its explicit antecedent in this clause."""
    m = _match(
        r"for (?:each|every) @entity( with (?:a |an )?@flag)? (?:, )?(?:find|identify|take) "
        rf"{_FIRST}([a-z]+|@flag|{_EVENT}) (?:day|date)",
        phrase,
    )
    if m[2].isalpha():
        event = r.detail if isinstance(r, RelatedRelease) else r
        prefix, _ = event.flag.casefold().split()
        require(bool(m[1]) and prefix == m[2] and len(prefix) >= 3)
        return "flag"
    if m[2] == "@flag":
        return "flag"
    require(not m[1])
    return _event(m[2], r)


def _between(text: str, r: Release):
    """Find the first eligible close, not the first close anywhere in history."""
    bounds, measure = re.split(r" [.;] ", text)
    start, stop = bounds.split(" and ")
    opening = _start(start, r)
    close = _match(
        _FIRST + rf"(?:(?:strictly )?later ({_EVENT}) (?:date|day)|({_EVENT}) (?:date|day) "
        r"(?:strictly )?after (?:that|that day|that date))",
        stop,
    )
    closing = _event(close[1] or close[2], r)
    total = _match(
        r"(?:what (?:was|is) (?:the )?total|sum|add up|total) (?:all )?(?:signed |net )?"
        rf"(@units|@cents) (?:for|from|of) ({_EVENT}) strictly between (?:the|those|these) (?:dates|days)"
        r"(?: across (?:all )?@entity(?: with both (?:dates|days))?)?",
        measure,
    )
    unit, target = total[1][1:], _event(total[2], r)
    plan = dict(
        steps=[
            ["window", ["entity"], dict(v0=["min", ["if", opening, "day"]])],
            ["window", ["entity"], dict(v1=["min", ["if", ["and", closing, ["gt", "day", "v0"]], "day"]])],
            ["filter", ["and", target, ["gt", "day", "v0"], ["lt", "day", "v1"]]],
        ],
        result=["sum", unit],
    )
    return _finish(
        r,
        unit,
        plan,
        group="entity",
        period="first to first later date",
        bounds="exclude both dates",
    )


def options(question: str, release: Release) -> list[dict]:
    r = _checked(release)
    try:
        require(type(question) is str and 0 < len(question) <= 1500 and eligible(question, r))
        text = link(_normalized(question), r).removesuffix(" ?").removesuffix(" .")
        if " followed " in text:
            return [_dates(text, r)]
        if "@opened" in text:
            return [_since_opening(text, r)]
        if " strictly between " in text:
            return [_between(text, r)]
    except _ERRORS:
        return []
    return []
