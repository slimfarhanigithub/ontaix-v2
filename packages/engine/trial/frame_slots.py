"""Bind grouped threshold operations independently of the final measure.

A qualifying group and its reported events need not use the same event
predicate. No unconsumed word may qualify another operation by default.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, replace

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.clause_program import prepare
from trial.clause_ranges import _LIMITS
from trial.frame_rows import check_amount_unit
from trial.intent_path import _readable
from trial.relation_groups import _ASK, _DISTINCT, _REPORT, _one_of, _program
from trial.relation_path import _ERRORS, _consistent
from trial.relation_terms import link
from trial.role_path import _normalized
from trial.semantic_groups import _AXES, _GROUP, _empty_matches, _Group, _Measure

_AXIS = re.compile(rf"(?:(@r\d+) )?({_GROUP})(?: (?:in|from|within) (@r\d+))? ")
_BOUNDS = _LIMITS | {"equal to": "eq", "exactly": "eq", "exceeded": "gt", "exceeding": "gt"}
_BOUND = re.compile(
    r"(?<!\S)(" + "|".join(sorted(_BOUNDS, key=len, reverse=True)) + r") ([+-]?[0-9]{1,18})(?!\S)"
)
_VALUE = r"(?:(?:the|a|an|their|its) )?(?:(?:total|net|combined|sum of|total of) )(?:signed )?(@units|@cents)"
_SOURCE = re.compile(
    r"(?:(@s\d+(?: or @s\d+)*) )?@event"
    r"(?: (?:at|in) (?:either )?(@a\d+(?: or @a\d+)*))?"
    r"(?: (with|without) (?:an? )?(?:(positive|negative) (@units|@cents)|(@flag)))?"
)
_WHERE = re.compile(
    r"^(?:(?:who|which|where|when|that|whose|on which|at which) )?"
    r"(?:(?:had|have|recorded|logged|registered|reported|with|having|saw|received|contained|hosted) )?"
)
_ADDITIVE = re.compile(
    r"(?:what (?:was|is|were|are) (?:the )?|give me (?:the )?)"
    r"(?:sum of|total|net|combined) |(?:sum|add up|total) (?:the )?"
)
_GRAMMAR = {
    "area": {"at", "in", "across"},
    "entity": {"for", "from", "across", "by"},
    "day": {"on", "during", "across"},
}


@dataclass(frozen=True)
class _Operand(_Measure):
    signed_field: str | None = None

    def condition(self, release: Release) -> list | str | None:
        clauses: list = [_one_of(x, release) for x in (self.status, self.area) if x]
        if self.flag is not None:
            clauses.append("flag" if self.flag else ["not", "flag"])
        if self.sign:
            clauses.append(["gt" if self.sign == "positive" else "lt", self.signed_field, 0])
        if not clauses:
            return None
        return clauses[0] if len(clauses) == 1 else ["and", *clauses]


def _events(text: str, metric: str = "rows") -> _Operand:
    m = _SOURCE.fullmatch(text)
    if not m:
        raise ValueError
    require("either" not in text.split() or " or " in (m[2] or ""))
    require(not m[4] or m[3] == "with")
    flag = (m[3] == "with") if m[6] else None
    return _Operand(metric, m[1], m[2], flag, m[4], m[5][1:] if m[5] else None)


def _amount(source: str, metric: str) -> _Operand:
    if not source:
        return _Operand(metric)
    source = re.sub(r"^(?:on|for|from|across|of) (?:all )?", "", source)
    return _events(source, metric)


def _output(text: str) -> _Operand:
    """Parse only the event contribution requested from each qualifying group."""
    text = re.sub(r" (?:took place|occurred|were (?:logged|recorded)|in total)$", "", text)
    if m := _ADDITIVE.match(text):
        amount = re.fullmatch(r"(?:signed |net )?(@units|@cents)(?: (.+))?", text[m.end() :])
        if not amount:
            raise ValueError
        return _amount(amount[2] or "", amount[1][1:])
    count = re.match(_ASK, text)
    if not count:
        raise ValueError
    value = text[count.end() :].removeprefix("all ")
    if m := re.fullmatch(r"(?:signed |net )?(@units|@cents)(?: (.+))?", value):
        require(text.startswith("how many "))
        return _amount(m[2] or "", m[1][1:])
    return _events(value)


def _focus(body: str):
    """Split the result role and the group subject in either order."""
    output = None
    if " , " in body and (front := re.match(r"(?:for|across|among|on) (?:all )?", body)):
        subject, request = body[front.end() :].split(" , ")
        output = _output(request)
    else:
        request = re.match(_ASK + _DISTINCT, body)
        if request and _AXIS.match(body[request.end() :]):
            subject = body[request.end() :]
        else:
            marker = re.search(
                r" (?:on|from|for|across|in|at|during|by) (?:all )?(?=(?:@r\d+ )?(?:" + _GROUP + r") )", body
            )
            if marker is None:
                raise ValueError
            subject = body[marker.end() :]
            output = _output(body[: marker.start()])
    axis = _AXIS.match(subject)
    if not axis:
        raise ValueError
    zone = axis[1] or axis[3] or ""
    key = _AXES[axis[2].removeprefix("calendar ")]
    require(not zone or (key == "entity" and not (axis[1] and axis[3])))
    return key, zone, output, subject[axis.end() :]


def _distinct(before: str, after: str) -> _Operand:
    count = re.match(rf"{_DISTINCT}({_GROUP})(?: |$)", after)
    if not count:
        raise ValueError
    axis = _AXES[count[1].removeprefix("calendar ")]
    residue = after[count.end() :]
    if before:
        require(not residue)
        source, prep = before.rsplit(" ", 1)
        require(prep in _GRAMMAR[axis])
        source = re.sub(r"^(?:were|are) ", "", source)
        source = re.sub(r" (?:were |are )?(?:recorded|logged|reported)$", "", source)
    elif residue:
        marker = re.match(r"(?:with|having|that (?:had|recorded|logged)) (?:an? )?", residue)
        if not marker:
            raise ValueError
        source = residue[marker.end() :]
    else:
        return _Operand(axis)
    event = _events(source, axis)
    require(not (axis == "area" and event.area))
    return event


def _threshold(clause: str):
    text = _WHERE.sub("", clause, count=1)
    if text.startswith("no ") and not _BOUND.match(text):
        return _events(text[3:]), "eq", 0
    text = re.sub(
        r"(?<!\S)([0-9]+) or (more|fewer|less)(?!\S)",
        lambda m: ("at least " if m[2] == "more" else "at most ") + m[1],
        text,
    )
    (bound,) = _BOUND.finditer(text)
    before = text[: bound.start()].strip()
    after = text[bound.end() :].strip()
    op, n = _BOUNDS[bound[1]], int(bound[2])
    if amount := re.match(_VALUE + r"(?: |$)", before):
        source = before[amount.end() :]
        source = re.sub(r"(?:^| )(?:is|was|were|are|of)$", "", source)
        if after.startswith(amount[1]):
            after = after[len(amount[1]) :].strip()
        require(not source or not after)
        return _amount(source or after, amount[1][1:]), op, n
    if not before and (amount := re.match(_VALUE + r"(?: |$)", after)):
        return _amount(after[amount.end() :], amount[1][1:]), op, n
    if not before and (amount := re.match(r"(@units|@cents) in total(?: |$)", after)):
        return _amount(after[amount.end() :], amount[1][1:]), op, n
    require(n >= 0)
    if before or re.match(rf"{_DISTINCT}(?:{_GROUP})(?: |$)", after):
        # A leading event phrase asserts that the events occurred.
        # A nonpositive lower bound cannot establish that on its own.
        require(not before or not _empty_matches([op, "", n]))
        return _distinct(before, after), op, n
    return _events(after), op, n


def _program_for(text: str, r: Release) -> dict:
    body, *tails = re.split(r" [?.;] ", text.removesuffix(" ?").removesuffix(" ."))
    key, zone, output, conditions = _focus(body)
    noun = {"day": r"(?:calendar )?(?:day|date)", "area": "@area", "entity": "@entity"}[key]
    if tails:
        require(
            not output
            and len(tails) == 1
            and bool(re.fullmatch(rf"count each {noun} (?:only )?once", tails[0]))
        )
    group = _Group(r, [key])
    clauses = re.split(r" (?:and|but) (?!equal to )", conditions)
    require(1 <= len(clauses) <= 3)
    present = set()
    needs_presence = set()
    labels = []
    words = {"ge": "at least", "gt": "over", "le": "at most", "lt": "below", "eq": "exactly"}
    previous = None
    for clause in clauses:
        side, op, n = _threshold(clause)
        require(side.metric != key and not (key == "area" and side.area))
        # A trailing site on coordinated counts might apply to both.
        # A new finite verb can start an independently scoped clause.
        if previous and side.area and not previous.area:
            require(bool(re.match(r"(?:had|have|recorded|logged|registered|reported) ", clause)))
        previous = side
        column = group.column(side)
        test = [op, column, n]
        require(test not in group.tests)
        group.tests.append(test)
        labels.append(f"{side.metric} {words[op]} {n}")
        rows = replace(side, metric="rows")
        if not _empty_matches(test):
            present.add(rows)
        elif side.metric in ("units", "cents") and side.condition(r):
            needs_presence.add(rows)
    require(needs_presence <= present)
    # No implicit enumeration of missing days, empty sites or unobserved subjects.
    require(bool(present) or (key == "entity" and isinstance(r, RelatedRelease)))
    report = output.metric if output else _REPORT[key]
    require(not (output and key == "area" and output.area))
    field = group.column(output) if output else None
    plan = _program(group, zone, "", _REPORT[key])
    if field:
        plan["result"] = ["sum", field]
    roles = dict(group=key, criteria=" and ".join(labels), total=report)
    return dict(typed=plan, report=report, roles=roles)


def options(question: str, release: Release) -> list[dict]:
    try:
        r = _checked(release)
        q = _normalized(_readable(question, r))
        text = link(q, r)
        require(len(text.split()) <= 144)
        selected = _program_for(text, r)
        check_amount_unit(q, selected["report"])
        prepare(selected["typed"], r)
        require(_consistent(q, selected["typed"], r))
        return [selected]
    except _ERRORS:
        return []
