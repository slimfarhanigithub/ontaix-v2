"""Assemble a comparison from independently scoped operations.

Membership is tested on event counts, never inferred from nonzero signed
amounts. Only a fully resolved pair of operands can share an omitted subject.
The model may decline. Admission and both physical plan checks still apply.
"""

from __future__ import annotations

import re
from dataclasses import replace

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.clause_program import prepare
from trial.portable_admission import eligible
from trial.relation_groups import _ASK, _DISTINCT, _REPORT, _comparison, _program, _status_names
from trial.relation_path import _ERRORS, _consistent
from trial.relation_terms import link
from trial.role_path import _normalized
from trial.semantic_groups import _AXES, _GROUP, _Group, _Measure

_ORDER = r"(?:more|greater|higher|less|lower|fewer)"
_VERB = r"(?:log|record|report|post|have|show|generate|account for)"
_MODIFIER = r"(?:an? )?(?:strictly )?"
_METRIC = r"(?:(?:net|total|signed|combined) )?(@units|@cents)|(@s\d+ )?@event"
_AREA = r"@a\d+"
_ACTOR = rf"(?:{_AREA}|@s\d+ @event)"
_ASK_HEAD = re.compile(rf"{_ASK}{_DISTINCT}(?:(@r\d+) )?({_GROUP}) ")
_UNIT = {"rows": "event count", "units": "net quantity", "cents": "net cents"}
_OP = {"gt": "higher", "lt": "lower"}


def _op(word):
    return "gt" if word in ("more", "greater", "higher") else "lt"


def _metric(value: str):
    m = re.fullmatch(_METRIC, value)
    if m is None:
        raise ValueError
    return (m[1][1:] if m[1] else "rows"), m[2].strip() if m[2] else None


def _active(text: str):
    """The two names are actors. Their shared metric may name a status."""
    match = re.fullmatch(rf"({_ACTOR}) {_VERB} {_MODIFIER}({_ORDER}) (.+?) than ({_ACTOR})", text)
    if match is None:
        return None
    metric, status = _metric(match[3])
    a, b = match[1], match[4]
    require(a.startswith("@a") == b.startswith("@a"))
    if a.startswith("@a"):
        left, right = _Measure(metric, status, a), _Measure(metric, status, b)
    else:
        require(not status)
        left, right = (_Measure(metric, member.split()[0]) for member in (a, b))
    return _op(match[2]), left, right


def _sides(text: str, group: _Group):
    # A smaller number of charges is not a smaller monetary sum.
    require(not re.search(r"\bfewer (?:net |signed |total )?@cents\b", text))
    active = _active(text)
    if active:
        return active
    # In a verbal cost comparison the verb supplies the unit, but
    # only when that noun is actually part of the released measure.
    cost = re.fullmatch(rf"cost(?:s)? (more|less) to (@s\d+) at ({_AREA}) than at ({_AREA})", text)
    if cost:
        r = group.release
        e = r.detail if isinstance(r, RelatedRelease) else r
        require("cost" in e.fields[5].split("_"))
        return _op(cost[1]), _Measure("cents", cost[2], cost[3]), _Measure("cents", cost[2], cost[4])
    # Let the shared operand reader bind repeated units and elliptical places.
    text = re.sub(rf"^{_MODIFIER}(?:higher|greater) (?=.+? than )", "more ", text)
    text = re.sub(rf"^{_MODIFIER}lower (?=.+? than )", "less ", text)
    # Amounts on a pair of statuses may share a preposition, or repeat it
    # after a pronoun referring to the amount. No implicit location transfer.
    text = re.sub(r"\bsigned (?=@units|@cents)", "net ", text)
    text = re.sub(
        r"^((?:more|less) (?:total |net )?@(?:units|cents) (on|for) @s\d+ @event than )"
        r"(?=@s\d+ @event$)",
        r"\1\2 ",
        text,
    )
    if repeated := re.fullmatch(
        r"(?:the )?((?:total |net )?@(?:units|cents)) ((?:on|for) @s\d+ @event) "
        r"(exceed(?:ed|s)?|(?:was |were )?(?:higher|lower|greater) than) those ((?:on|for) @s\d+ @event)",
        text,
    ):
        text = f"{repeated[1]} {repeated[2]} {repeated[3]} {repeated[1]} {repeated[4]}"
    linked = _comparison(text, group)
    if linked is None:
        raise ValueError
    return linked


def _parts(text: str):
    """Separate the count focus, one or two conditions and independent conventions."""
    main, *tails = re.split(r" [?.;] ", text.removesuffix(" ?").removesuffix(" ."))
    front = re.match(r"(?:for|using|considering|counting) (?:only )?(@s\d+ @event) , ", main)
    if front:
        tails.append("use only " + front[1])
        main = main[front.end() :]
    head = _ASK_HEAD.match(main)
    if head is None:
        raise ValueError
    axis = _AXES[head[2].removeprefix("calendar ")]
    require(not head[1] or axis == "entity")
    body = main[head.end() :]
    require(not re.search(r"\b(?:was|were) @s\d+\b(?! @event)", body))
    body = re.sub(
        r"^(?:(?:where|that|which|on which) )?(?:(?:had|have|did|with|recorded|logged|was|were) )?",
        "",
        body,
    )
    clauses = re.split(
        r"(?: ,)? (while|but|and) (?=(?:logging|posting|recording|showing|had|(?:a )?(?:strictly )?"
        + _ORDER
        + r") )",
        body,
    )
    require(len(clauses) in (1, 3))
    if len(clauses) == 3 and " than " not in clauses[0]:
        # A shared object belongs to both predicates only for the same
        # explicit actor. Rebuild that actor for each separate comparison.
        first = re.fullmatch(rf"({_ACTOR} {_VERB} )({_MODIFIER}{_ORDER} .+)", clauses[0])
        last = re.fullmatch(rf"({_MODIFIER}{_ORDER} .+?) than ({_ACTOR})", clauses[2])
        if not first or not last or clauses[1] not in ("but", "and"):
            raise ValueError
        clauses[0] += f" than {last[2]}"
        clauses[2] = first[1] + clauses[2]
    return axis, head[1] or "", clauses, tails


def _opposition(group: _Group, parts):
    first = parts[0]
    # An explicit event in both named places can require presence alone.
    present = re.fullmatch(
        rf"(?:at least 1|an?) (@s\d+) @event (?:in|at) both ({_AREA}) and ({_AREA})", first
    )
    if present:
        require(len(parts) == 1)
        return _Measure("rows", present[1], present[2]), _Measure("rows", present[1], present[3]), []
    paired = re.fullmatch(
        r"both (@s\d+)(?: @event)? and (@s\d+) @event and "
        r"(?:incurred|reported|recorded|had|posted) (.+)",
        first,
    )
    op, left, right = _sides(paired[3] if paired else first, group)
    if paired:
        require(len(parts) == 1 and left.area is right.area is None)
        require({paired[1], paired[2]} == {left.status, right.status})
    require(left.metric in _UNIT and right.metric == left.metric)
    tests = [(op, left.metric)]
    a, b = replace(left, metric="rows"), replace(right, metric="rows")
    if len(parts) == 3:
        second = re.sub(r"^(?:logging|posting|recording|showing|had) ", "", parts[2])
        bare = re.fullmatch(rf"{_MODIFIER}({_ORDER}) (.+)", second)
        if bare and " than " not in second:
            # Only a coordinated predicate can reuse an actor as its subject.
            require(parts[1] in ("while", "but") and _active(first) is not None)
            unit, status = _metric(bare[2])
            require(status is None and not (left.status and left.area))
            require(not (bare[1] == "fewer" and unit == "cents"))
            op = _op(bare[1])
        else:
            op, c, d = _sides(second, group)
            unit = c.metric
            require(unit in _UNIT and d.metric == unit)
            other = replace(c, metric="rows"), replace(d, metric="rows")
            require(other in ((a, b), (b, a)))
            if other == (b, a):
                op = "gt" if op == "lt" else "lt"
        require(unit != left.metric)
        tests.append((op, unit))
    return a, b, tests


def _scope(group: _Group, a: _Measure, b: _Measure, tests, tails):
    status = a.status if a.status == b.status else None
    by_site = a.area != b.area
    require(a != b and (by_site != (a.status != b.status)))
    require((a.flag, a.sign) == (None, None) == (b.flag, b.sign))
    require(a.area is None or group.keys != ["area"])
    require((a.status is None) == (b.status is None) and (a.area is None) == (b.area is None))
    head = {"day": "(?:calendar )?(?:days?|dates?)", "area": "@area", "entity": "@entity"}[group.keys[0]]
    both = not tests
    guarded = set()
    global_filter = generic_guard = False
    for part in (p for tail in tails for p in re.split(" and (?=require |exclude ties)", tail)):
        part = re.sub(rf"^(?:compare|include|count) only {head} (?:with|having) ", "require ", part)
        if m := re.fullmatch(r"(?:use|compare|include|count) only (@s\d+) @event", part):
            require(by_site and status in (None, m[1]))
            status = m[1]
            global_filter = True
        elif m := re.fullmatch(
            rf"for each {head} , (?:add up|sum) (?:the )?(?:signed |net )?(@units|@cents) "
            r"(?:of|for) (?:all )?(?:its )?(@s\d+) @event separately at (?:the 2|both) @area",
            part,
        ):
            require(by_site and m[1][1:] in {unit for _, unit in tests} and status in (None, m[2]))
            # A local measure qualification cannot change a different total.
            require(len(tests) == 1 or status == m[2])
            status = m[2]
        elif m := re.fullmatch(
            rf"require (?:an?|at least 1)(?: (@s\d+))?(?: @event)? (?:at|in) "
            rf"(?:each of the 2|both|each) @area(?: on the same {head})?",
            part,
        ):
            require(by_site)
            if m[1]:
                guarded.add(m[1])
            elif "@event" in part:
                generic_guard = True
            both = True
        elif m := re.fullmatch(
            r"require (?:both (\S+) (?:to be present|to occur)|(?:an?|at least 1) @event of each (\S+))", part
        ):
            name = m[1] or m[2]
            require(
                name in {"groups", "sides"}
                or name in ({"@area"} if by_site else _status_names(group.release))
            )
            both = True
        elif part == "include signed adjustments in both comparisons":
            require({unit for _, unit in tests} == {"cents", "units"})
        elif re.fullmatch(r"(?:exclude|leave out|ignore|omit) ties", part):
            require(bool(tests))
        else:
            require(bool(re.fullmatch(rf"count each {head} (?:only )?once", part)))
    require(not guarded or guarded == {status})
    require(not (status and generic_guard and not global_filter))
    if status:
        a, b = replace(a, status=status), replace(b, status=status)
    return a, b, both


def _label(side: _Measure, r: Release) -> str:
    event = r.detail if isinstance(r, RelatedRelease) else r
    state = event.states[int(side.status[2:])][0] if side.status else ""
    if not side.area:
        return state
    return ((state + " at ") if state else "") + event.permitted_areas[int(side.area[2:])]


def options(question: str, release: Release) -> list[dict]:
    try:
        r = _checked(release)
        require(type(question) is str and 0 < len(question) <= 1500 and eligible(question, r))
        q = _normalized(question)
        text = link(q, r)
        require(len(text.split()) <= 160)
        axis, zone, parts, tails = _parts(text)
        group = _Group(r, [axis])
        a, b, tests = _opposition(group, parts)
        a, b, both = _scope(group, a, b, tests, tails)
        both = both or parts[0].startswith("both ")
        if both:
            group.tests.extend([["gt", group.column(s), 0] for s in (a, b)])
        for op, metric in tests:
            group.tests.append(
                [op, group.column(replace(a, metric=metric)), group.column(replace(b, metric=metric))]
            )
        report = _REPORT[axis]
        plan = _program(group, zone, "", report)
        require(_consistent(q, plan, r))
        prepare(plan, r)
        roles = dict(
            group=axis,
            first=_label(a, r),
            second=_label(b, r),
            comparison=" and ".join(_OP[op] + " " + _UNIT[unit] for op, unit in tests) or "presence",
            presence="both required" if both else "missing side counts as zero",
        )
        return [dict(report=report, typed=plan, roles=roles)]
    except _ERRORS:
        return []
