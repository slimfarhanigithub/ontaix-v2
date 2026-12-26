"""Compose conditional aggregates at one declared grain from complete, linked clauses.

The grammar allows an operand to be an explicit union, an existence test to
bind either operand independently and a second measure to compare the same
two populations. Shares use exact cross-products on positive contributions.
"""

from __future__ import annotations

import re
from dataclasses import replace

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.relation_groups import _ASK, _DISTINCT, _one_of, _program
from trial.relation_path import _ERRORS, _consistent
from trial.relation_terms import link
from trial.role_binding import validate_filters
from trial.role_path import _normalized
from trial.semantic_groups import _Group, _Measure

_REPORT = {
    "@area": ("area", "areas"),
    "@entity": ("entity", "entities"),
    "days": ("day", "days"),
    "dates": ("day", "days"),
}
_WRAPPER = r"(?:(?:where|that|which) )?(?:(?:had|have|recorded|logged|received|saw|with|did|having) )?"
_REL = r"(?:more|less|fewer)"
_AMOUNT = r"(?:(?:total|net|combined) )?(@units|@cents)(?: in total)?"
_PREP = r"(?:from|for|in|on|during|across)"
_ACCOUNT = r"(?:account(?:ed)? for|make up|made up|represent(?:ed)?)"
_SHARE = r"(?:share|percentage|proportion|fraction)"
_RATIO = r"(larger|smaller|higher|lower|greater)"
_OP = {
    "more": "gt",
    "less": "lt",
    "fewer": "lt",
    "higher": "gt",
    "lower": "lt",
    "larger": "gt",
    "smaller": "lt",
    "greater": "gt",
}


class _Pool(_Measure):
    """One named set. Its members share a dimension and never span status and place."""

    def condition(self, release: Release) -> list | str | None:
        named = self.status or self.area
        return _one_of(named, release) if named else super().condition(release)


def _pool(text: str) -> _Pool:
    """Bind all detached status or place names to the same explicit operand."""
    if text in ("@flag @event", "@event with @flag", "@event with a @flag", "@event with an @flag"):
        return _Pool("rows", flag=True)
    if text in ("@event without @flag", "@event without a @flag", "@event without an @flag"):
        return _Pool("rows", flag=False)
    location = re.match(r"^(?:@event )?(?:at|in) ", text)
    if location:
        text = text[location.end() :]
        require(text.startswith("@a"))
    joint = text.endswith((" combined", " together"))
    if joint:
        text = text.rsplit(" ", 1)[0]
    delimiter = " and " if joint and " and " in text else " or "
    items = [w.removesuffix(" @event") for w in text.split(delimiter)]
    require(0 < len(items) <= 8 and len(set(items)) == len(items))
    labels = " or ".join(sorted(items))
    if all(re.fullmatch(r"@s\d+", w) for w in items):
        return _Pool("rows", status=labels)
    require(all(re.fullmatch(r"@a\d+", w) for w in items))
    return _Pool("rows", area=labels)


def _disjoint(a: _Pool, b: _Pool, axis: str) -> None:
    if a.flag is not None or b.flag is not None:
        require(a.flag is not None and b.flag is not None and a.flag != b.flag)
        return
    require(bool(a.status) == bool(b.status) and not (axis == "area" and a.area))
    left = (a.status or a.area or "").split(" or ")
    right = (b.status or b.area or "").split(" or ")
    require(set(left).isdisjoint(right))


def _side(text: str, metric: str | None = None) -> tuple[str, _Pool]:
    amount = re.fullmatch(rf"{_AMOUNT} (.+)", text)
    if amount:
        unit = amount[1][1:]
        require(metric in (None, unit))
        text = amount[2]
    elif metric in ("units", "cents"):
        unit = metric
    else:
        side = _pool(text)
        require(not side.area or "@event" in text)
        return "rows", side
    # An omitted repeated measure must have a preposition, not a bare count.
    joined = re.fullmatch(rf"({_PREP}|at) (.+)", text)
    if not joined:
        raise ValueError("No amount operand")
    if joined[1] in ("at", "in"):
        require(joined[2].startswith("@a"))
    return unit, _pool(joined[2])


def _comparison(clause: str, pair: tuple[_Pool, _Pool] | None) -> tuple[str, str, _Pool, _Pool]:
    """Recover omitted right-hand event counts only in a two-member opposition."""
    text = re.sub("^" + _WRAPPER, "", clause)
    a, than, b = text.partition(" than ")
    active = re.fullmatch(rf"(.+?) (?:{_ACCOUNT}) ({_REL}) (?:in )?{_AMOUNT}", a)
    if active:
        require(bool(than))
        left = _pool(active[1])
        op, metric, right = active[2], active[3][1:], _pool(b)
    else:
        prefix = re.fullmatch(rf"(?:strictly )?({_REL}) (.+)", a)
        if not prefix:
            raise ValueError("No strict comparison")
        op = prefix[1]
        metric, left = _side(prefix[2])
        if than:
            other, right = _side(b, metric)
            require(metric == other)
        elif pair and metric == "rows" and left in pair:
            right = pair[1] if pair[0] == left else pair[0]
        else:
            raise ValueError("Missing second operand")
    if pair:
        require({left, right} == set(pair))
    return _OP[op], metric, left, right


def _guards(text: str) -> list[tuple[_Pool, int]]:
    if text.startswith("both "):
        left, right = text.removeprefix("both ").split(" and ")
        return [(_pool(left), 1), (_pool(right), 1)]
    guards = []
    for part in re.split(r" and (?=at least )", text):
        bound = re.fullmatch(r"at least ([1-9][0-9]{0,17}) (.+)", part)
        if not bound:
            raise ValueError("Malformed presence bound")
        guards.append((_pool(bound[2]), int(bound[1])))
    return guards


def _conditions(group: _Group, body: str, tails: list[str], head: str) -> None:
    guards: list[tuple[_Pool, int]] = []
    stripped = re.sub("^" + _WRAPPER, "", body)
    if stripped.startswith(("both ", "at least ")):
        # Split before the comparison verb, never at the internal coordination
        # of a union or the first half of a presence requirement.
        prefix, body = re.split(
            r" (?:and|where|that) (?=(?:had|have|recorded|logged|received|saw|more|less|fewer) )",
            stripped,
            maxsplit=1,
        )
        guards.extend(_guards(prefix))
    clauses = re.split(
        r"(?: ,)? (?:despite|even though they|but|and(?= (?:had|have|recorded|logged|more|fewer|less) )) ",
        body,
    )
    require(1 <= len(clauses) <= 2)
    op, metric, left, right = _comparison(clauses[0], None)
    _disjoint(left, right, group.keys[0])
    pair = left, right
    for extra in tails:
        if extra in ("require both groups to be present", "both groups must be present"):
            guards.extend((x, 1) for x in pair)
        elif extra in ("exclude ties", "ignore ties"):
            continue
        else:
            prefix = re.fullmatch(
                rf"(?:only (?:compare|include|count)|(?:compare|include|count) only) {head} "
                r"(?:with|that had|having) (.+)",
                extra,
            )
            if not prefix:
                raise ValueError("Unbound constraint")
            guards.extend(_guards(prefix[1]))
    guarded = {member for member, _ in guards}
    require(len(guards) == len(guarded) and guarded <= set(pair))
    for member, n in guards:
        column = group.column(member)
        group.tests.append(["gt", column, 0] if n == 1 else ["ge", column, n])

    def add(order: str, measure: str, a: _Pool, b: _Pool):
        lvalue = group.column(replace(a, metric=measure))
        rvalue = group.column(replace(b, metric=measure))
        group.tests.append([order, lvalue, rvalue])

    add(op, metric, left, right)
    if len(clauses) == 2:
        # A contrast can elide the second side. Plain "and" requires it explicitly.
        if " than " not in clauses[1]:
            require(bool(re.search(r" (?:despite|even though|but) ", body)))
        order, other, a, b = _comparison(clauses[1], pair)
        require(other != metric)
        add(order, other, a, b)


def _axis(text: str, head: str) -> str:
    text = re.sub(rf"^(?:the {head} |each {head} |the |its |their )", "", text)
    if text in ("@event", "total @event", "number of @event", "@event count", "total @event count"):
        return "rows"
    amount = re.fullmatch(_AMOUNT, text)
    if not amount:
        raise ValueError("Missing share axis")
    return amount[1][1:]


def _shares(group: _Group, body: str, tails: list[str], head: str) -> str:
    text = re.sub("^" + _WRAPPER, "", body)
    active = re.fullmatch(rf"(.+?) {_ACCOUNT} a {_RATIO} {_SHARE} of (.+?) than (?:of )?(.+)", text)
    if active:
        member = _pool(active[1])
        direction, first, second = active[2], active[3], active[4]
    else:
        passive = re.fullmatch(rf"a {_RATIO} {_SHARE} of (.+?) from (.+?) than of (.+?) from (.+)", text)
        if not passive:
            raise ValueError("Unbound share")
        member = _pool(passive[3])
        require(member == _pool(passive[5]))
        direction, first, second = passive[1], passive[2], passive[4]
    require(not (group.keys == ["area"] and member.area))
    a, b = _axis(first, head), _axis(second, head)
    require(a != b and "rows" in (a, b))
    field = b if a == "rows" else a
    positive = False
    for tail in tails:
        if re.fullmatch(rf"compare (?:the )?{_SHARE}s without rounding|do not round", tail):
            continue
        if re.fullmatch(
            rf"(?:(?:use|include|count) only|only (?:use|include|count)) @event (?:covering|with|having) "
            rf"(?:a )?positive (?:number of )?@{field}(?: and skip {head} with none)?"
            rf"|(?:ignore|exclude) (?:nonpositive|0 and negative) @{field}",
            tail,
        ):
            require(not positive)
            positive = True
        else:
            raise ValueError("Unbound share qualifier")
    require(positive)
    left = group.column(replace(member, metric=a))
    right = group.column(replace(member, metric=b))
    total_a = group.column(_Measure(a))
    total_b = group.column(_Measure(b))
    group.tests.append([_OP[direction], ["mul", left, total_b], ["mul", right, total_a]])
    return field


def propose(question: str, release: Release) -> dict | None:
    """Bind complete grouped requests. No fragment or raw value reaches the program."""
    try:
        require(type(question) is str and 0 < len(question) <= 1500)
        checked = _checked(release)
        q = _normalized(question)
        text = link(q, checked)
        require(len(text.split()) <= 200)
        body, *tails = re.split(r" [?.;] ", text.removesuffix(" ?").removesuffix(" ."))
        subject = re.fullmatch(
            rf"(?:(across all @area) , )?{_ASK}{_DISTINCT}(@entity|@area|(?:calendar )?(?:days|dates)) (.+)",
            body,
        )
        if not subject:
            return None
        head, body = subject[2].removeprefix("calendar "), subject[3]
        axis, report = _REPORT[head]
        require(not subject[1] or axis != "area")
        group = _Group(checked, [axis])
        field = None
        if re.search(rf"\b{_SHARE}\b", body):
            field = _shares(group, body, tails, head)
        else:
            _conditions(group, body, tails, head)
        plan = _program(group, "", "", report)
        if field:
            plan["steps"].insert(0, ["filter", ["gt", field, 0]])
        validate_filters(plan, checked)
        require(_consistent(q, plan, checked))
        return dict(report=report, typed=plan)
    except _ERRORS:
        return None
