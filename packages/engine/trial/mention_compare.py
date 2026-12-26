"""Bind comparison, population and counting conventions separately to an entity rollup.

Only the two local operands determine the measurement axis and comparison. A
repeated status elsewhere can specify presence, the winner or a zero convention.
"""

from __future__ import annotations

import re

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release
from trial.relation_groups import (
    _NOUN,
    _REGIONS,
    _RELATIVE,
    _VERBS,
    _comparison,
    _guard,
    _program,
    _status_names,
    _subject,
    _tail,
    _wording,
)
from trial.semantic_groups import _Group, _Measure

_ACTION = r"(?:log|logged|record|recorded|perform|performed|run|ran|running|report|reported)"
_AGENT = rf"(?:(?:that|which) )?(?:ever )?{_ACTION}"
_STATUS = r"@s\d+\b"
_COUNT = r"(?:(?:the )?(?:number|count) (?:of )?)?"
_AXIS = r"(?:(?:different|distinct|unique) )?(?:calendar )?(days|dates|@area)"
_HIGHER = {"higher", "greater", "larger"}
_PAIR = tuple[_Measure, _Measure]


def _members(text: str) -> str:
    """Bind the site as an agent. An elided verb may repeat only within this pair."""
    text = re.sub(rf"@area (?:that|which) ({_STATUS}) it\b", r"@area with \1", text)
    text = re.sub(rf"an? ({_STATUS}) 1\b", r"a \1 @event", text)
    agent = re.search(rf"@area {_AGENT} (?=(?:an? )?{_STATUS})", text)
    if agent:
        text = text[: agent.start()] + "@area with " + text[agent.end() :]
        # "More sites log A than log B" and "more sites log an A than a B".
        text = re.sub(
            rf" than (?:@area )?(?:{_AGENT} |(?=an? {_STATUS} @event))(?=(?:an? )?{_STATUS})",
            " than with ",
            text,
        )
        text = re.sub(rf" than (?={_STATUS}$)", " than with ", text)
        text = re.sub(rf"the number {_AGENT} (?=(?:an? )?{_STATUS})", "the number of @area with ", text)
    return _wording(text)


def _named(text: str, parts: list[str], group: _Group) -> tuple[str, _Measure, _Measure]:
    """The named side, not its position in the sentence, determines the direction."""
    first, second = re.finditer(_STATUS, text)
    require(first[0] != second[0])
    axis = re.search(_AXIS, text[: first.start()])
    if not axis:
        raise ValueError("No counting unit")
    options = set()
    for sep in re.compile(r" (?:versus|vs|against|with|and) ").finditer(text, first.end(), second.start()):
        left, right = text[: sep.start()], text[sep.end() :]
        right = re.sub(rf"^{_COUNT}(?=with |{_AGENT} )", axis[1] + " ", right)
        if re.fullmatch(_STATUS, right) and sep[0].strip() in {"vs", "versus"}:
            right = axis[1] + " with " + right
        try:
            result = _comparison(_members("more " + left + " than " + right), group)
        except ValueError:
            continue
        if result:
            options.add(result)
    ((_, lhs, rhs),) = options
    # The output request can precede or follow a counting convention.
    targets = []
    for i, part in enumerate(parts):
        head = re.match(
            r"(?:count (?:each |the )?@entity(?: once)?|(?:give me the number of|how many) @entity) "
            r"(?:if|where|when) ",
            part,
        )
        if head:
            named = re.fullmatch(
                rf"(?:the )?({_STATUS}) (?:count|total) (?:was|is) (?:strictly )?"
                r"(higher|lower|greater|smaller|larger)",
                part[head.end() :],
            )
            if not named or named[1] not in (lhs.status, rhs.status):
                raise ValueError("Unknown winner")
            targets.append((i, (named[1] == lhs.status) == (named[2] in _HIGHER)))
    ((index, greater),) = targets
    parts.pop(index)
    return ("gt" if greater else "lt"), lhs, rhs


def _population(body: str, parts: list[str]) -> tuple[str, str, str, str, bool]:
    """Only subject mentions can set the parent region or carry a fronted guard."""
    history = re.match(
        rf"^(?:looking )?across the (?:full|entire) history of each (?:({_REGIONS}) )?@entity , ", body
    )
    if history:
        body = body[history.end() :]
    named = body.startswith("for each ")
    if named:
        subject, sep, comparison = body.removeprefix("for each ").partition(" , compare ")
        require(bool(sep))
        comparison, sep, convention = comparison.partition(" , ")
        if sep:
            parts.insert(0, convention)
        body = "how many " + subject + " , compare " + comparison
    _, zone, area, population, rest = _subject(body, "entities")
    if history:
        require(not zone and not area)
        zone = history[1] or ""
    if named:
        guard, sep, rest = (" " + rest).partition(" , compare ")
        require(bool(sep) and not population)
        population = guard.strip()
    return zone, area, population, rest, named


def _clause(part: str, group: _Group) -> str:
    """A parent or site status is not evidence about the status of an event."""
    text = re.sub(rf"^{_RELATIVE}", "", part)
    # Check both subjects before the operand reader resolves an elided noun or verb.
    subject = r"(?:^| than (?:(?:they|it) )?)"
    if re.search(rf"{subject}(?:is|are|was|were) {_STATUS}(?! @event)", text):
        require(not isinstance(group.release, RelatedRelease))
    require(not re.fullmatch(rf"{_STATUS}", text))
    text = re.sub(rf"^(?:{_VERBS}) ", "", text)
    return re.sub(rf"^an? ({_STATUS}(?: @event)?) at least once$", r"at least 1 \1", text)


def _convention(part: str, group: _Group, pair: _PAIR, area: str) -> None:
    """Check optional instructions against the actual pair, including the zero unit."""
    axis = _NOUN.get(pair[0].metric)
    names = _status_names(group.release)
    if axis:
        unit = rf"(?:{axis})"
        units = r"(?:days?|dates?)" if pair[0].metric == "day" else "@area"
        zero = re.fullmatch(
            rf"(?:use|using) 0 (?:for an? (\w+) with no (?:matching )?(?:@event|{units})|"
            rf"if no {unit} {_ACTION} the (\w+))|"
            rf"(?:treat|treating) an? (?:missing|absent) (\w+) as 0 {units}",
            part,
        )
        if zero:
            require(not zero[2] or pair[0].metric == "area")
            require(next(v for v in zero.groups() if v) in names)
            return
        once = re.fullmatch(
            rf"(?:for each @entity , )?count each {unit} (?:only |at most )?once per (\w+)"
            r"(?: (?:per|for each|for that) @entity)?"
            r"(?:(?: ,)? even (?:if it appears (?:in both groups|on both sides)|"
            r"when both occurred that (day|date)))?",
            part,
        )
        if once:
            require(once[1] in names and (not once[2] or pair[0].metric == "day"))
            return
        part = (
            re.sub(rf"^count {unit}s with both ", r"count each day with both ", part)
            if pair[0].metric == "day"
            else part
        )
        part = re.sub(rf"both {unit} totals$", "both totals", part)
        part = re.sub(
            r" (?:once )?on (?:each side|both sides) (?:when|if) it ", " in both counts if it ", part
        )
        if re.fullmatch(rf"(?:an?|each) {unit} (?:can|may) count on both sides", part):
            return
    if re.fullmatch(
        r"(?:(?:an? )?empty (?:group|side) counts|(?:count|treat) empty (?:groups|sides)) as 0", part
    ):
        return
    both = re.fullmatch(r"both (\w+) must be present", part)
    if both and both[1] in names:
        part = "require both statuses to be present"
    _tail(group, [part], "entities", pair, area)


def propose(question: str, text: str, r: Release) -> dict | None:
    """Emit one entity comparison only when every linked clause has a supported role."""
    try:
        require(0 < len(question) <= 1500 and len(text.split()) <= 256)
        # The linker maps "one" and a digit to 1. Only a pronoun may stand for the repeated event.
        if re.search(rf"\ban? {_STATUS} 1\b", text):
            require(not re.search(r"\b1\b", question))
        body, *parts = re.split(r" [?.;] ", text.removesuffix(" ?").removesuffix(" ."))
        zone, area, population, rest, named = _population(body, parts)
        group = _Group(r, ["entity"])
        guards = [population] if population else []
        if named:
            op, lhs, rhs = _named(rest, parts, group)
        else:
            comparisons = []
            for part in re.split(r"(?: ,)? and ", rest):
                clause = _clause(part, group)
                result = _comparison(_members(clause), group)
                if result:
                    comparisons.append(result)
                else:
                    # A second "with" can qualify the right operand or introduce another side.
                    # Require an explicit predicate to bind this condition back to the entity.
                    if comparisons:
                        require(bool(re.match(rf"{_RELATIVE}(?!with )(?:{_VERBS}) ", part)))
                    guards.append(part)
            ((op, lhs, rhs),) = comparisons
        require(lhs.status is not None and rhs.status is not None and lhs.status != rhs.status)
        require(lhs.metric in ("area", "day", "rows", "units", "cents"))
        require(all(not (s.area or s.flag is not None or s.sign) for s in (lhs, rhs)))
        for guard in guards:
            require(not area and _guard(group, _wording(_clause(guard, group))))
        group.tests.append([op, group.column(lhs), group.column(rhs)])
        for sentence in parts:
            for part in re.split(r"(?: ,)? and | , (?=using )", sentence):
                _convention(part, group, (lhs, rhs), area)
        return _program(group, zone, area, "entities")
    except (ValueError, KeyError, TypeError):
        return None
