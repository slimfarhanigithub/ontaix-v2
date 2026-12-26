"""Closed English grammar for sharing a winning rank, then aggregating the winners.

The score, eligibility and contribution are separate calculations over the same
group. An event used for one of them need not participate in either of the others.
Only a typed proposal leaves this module. Authorization and execution stay outside.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.semantic_terms import atom

_AXES = {"@area": "area", "@region": "region", "day": "day", "month": "month"}
_DISTINCT = {"entities": "entity", "days": "day", "areas": "area"}
_QUANTITY = {"@units": "units", "@cents": "cents"}
_AXIS = r"(?:@area|@region|(?:calendar )?(?:day|month))"
_PARTITION = re.compile(rf"(?:within|in|for|at|on) (?:each|every) ({_AXIS}(?: and (?:each )?{_AXIS})?) , ")
_EXTREME = r"highest|greatest|largest|most|lowest|smallest|fewest|least"
_LOW = {"fewest", "least", "lowest", "smallest"}


@dataclass(frozen=True)
class _Minimum:
    field: str
    status: str | None
    n: int


@dataclass(frozen=True)
class _Score:
    op: str
    metric: str
    status: str | None
    ties: bool


@dataclass(frozen=True)
class _Payment:
    report: str
    status: str | None = None
    boundary: str | None = None
    relative: str = "eq"


def _scope(text: str, axes: list[str]) -> str:
    """Only consume references to previously established partition keys."""
    for token, key in _AXES.items():
        if key in axes:
            text = re.sub(rf" (?:(?:at|in|on|within) (?:the same|that)|that) {token}(?= |$)", "", text)
    if "area" in axes or "region" in axes:
        text = re.sub(r" there(?= |$)", "", text)
    return text


def _minimum(text: str, release: Release) -> _Minimum | None:
    rows = re.fullmatch(
        r"(?:consider|keep|include) (?:only )?@entity with "
        r"(?:at least ([1-9]\d{0,4}) |([1-9]\d{0,4}) or more )?(?:(@s\d+) )?@event",
        text,
    )
    if rows:
        return _Minimum("rows", rows[3], int(rows[1] or rows[2] or 1))
    event = release.detail if isinstance(release, RelatedRelease) else release
    verb = re.escape(event.item.lower().split()[-1].removesuffix("e") + "ed")
    match = re.fullmatch(
        r"(?:consider|keep|include) (?:only )?@entity "
        rf"(?:{verb}|active|with activity|with (?:at least 1 )?(?:(@s\d+) )?@event) "
        r"(?:on|at|in) (?:at least ([1-9]\d{0,4})|([1-9]\d{0,4}) or more) "
        r"(?:distinct|different) (?:calendar )?(days?|dates?|@area)",
        text,
    )
    if match is None:
        return None
    return _Minimum("area" if match[4] == "@area" else "day", match[1], int(match[2] or match[3]))


def _score(text: str, eligible: bool, excess: bool) -> _Score:
    match = re.fullmatch(
        r"(?:which|select|identify|find|keep|pick) (all |every )?(eligible |of those )?@entity "
        r"(tied for or held the lead in|tied for|recorded|with|had) (?:the )?(.+)",
        text,
    )
    if not match or (match[2] and not eligible):
        raise ValueError("Missing or unsupported set of competitors")
    lead = match[3].endswith("lead in")
    ties = lead or bool(match[1])
    body = ("highest " if lead else "") + match[4]
    if excess:
        require(bool(re.fullmatch(r"(?:highest|largest|greatest) positive excess", body)))
        return _Score("max", "cents", None, ties)
    parsed = re.fullmatch(rf"({_EXTREME}) (?:number of |count of )?(?:(@s\d+) )?@event", body)
    if parsed:
        return _Score("min" if parsed[1] in _LOW else "max", "rows", parsed[2], ties)
    quantity = re.fullmatch(
        rf"({_EXTREME}) (total |combined |sum of )?(?:net |signed )?(@units|@cents)( in total)?"
        r"(?: (?:across|over|on|from|for) (?:all )?(?:their )?(?:(@s\d+) )?@event)?",
        body,
    )
    if quantity is None or not (quantity[2] or quantity[4] or quantity[1] in {"most", "fewest", "least"}):
        raise ValueError("Ambiguous score aggregation")
    op = "min" if quantity[1] in _LOW else "max"
    return _Score(op, _QUANTITY[quantity[3]], quantity[5], ties)


def _payment(text: str, score: _Score, axes: list[str]) -> _Payment:
    if re.fullmatch(
        r"how many (?:distinct |different |unique )@entity (?:won|were (?:selected|winners))", text
    ):
        return _Payment("entities")
    axis = re.fullmatch(r"how many (?:distinct )?(@area|days) had (?:a winner|winners)", text)
    if axis:
        report = "areas" if axis[1] == "@area" else "days"
        require(_DISTINCT[report] in axes)
        return _Payment(report)
    count = re.fullmatch(r"how many (?:(@s\d+) )?@event did (?:the )?(?:winning|selected) @entity have", text)
    if count:
        return _Payment("rows", count[1])
    total = re.fullmatch(
        r"(across (?:all )?(?:such |the )?(?:leaders|winners) , )?"
        r"(?:what (?:is|was) the (?:combined|total|sum of|net)|how many|sum(?: the)?|total)"
        r" (?:net |signed )?"
        r"(@units|@cents)(?: in total)?(?: were (?:logged|recorded))? "
        r"(?:of|across|on|from|for) (?:all )?(?:(@s\d+) )?@event(.*)",
        text,
    )
    if total is None:
        raise ValueError("Incomplete winning contribution")
    report = _QUANTITY[total[2]]
    tail = total[4]
    if total[1]:
        time = re.fullmatch(
            r" on days strictly (after|before) (?:that |each )?@entity (last|first) (@s\d+) @event",
            tail,
        )
        if time:
            require(time[3] == score.status)
            return _Payment(report, total[3], time[2], "gt" if time[1] == "after" else "lt")
        require(not tail)
        return _Payment(report, total[3])
    event = re.fullmatch(
        r"(?: (?:for|of|from|by) (?:the )?(?:selected|winning) @entity"
        r"| each (?:winning|selected) @entity had)"
        r"(?: on (?:its |their )?(?:own )?(first|last) (?:@event )?day)?",
        tail,
    )
    if not event:
        raise ValueError("Unbound contribution")
    return _Payment(report, total[3], event[1])


def _tail(clauses: list[str], axes: list[str], excess: bool, pay: _Payment) -> bool:
    ties = False
    for text in clauses:
        for clause in text.split(" , "):
            part = clause.removeprefix("and ")
            if re.fullmatch(
                r"(?:include|keep) (?:all|every) (?:ties|tied leaders?|@entity tied for first)", part
            ):
                ties = True
            elif re.fullmatch(r"(?:return|use|give) 0 if (?:there are no winners|none qualify)", part):
                continue
            elif part == "count each qualifying " + (pay.status + " " if pay.status else "") + "@event once":
                require(pay.report not in _DISTINCT)
            elif excess and part == "@region with no positive excess contribute 0":
                require("region" in axes)
            else:
                scope = re.fullmatch(
                    r"count each (@area|@region|day|month) separately and use 0 for \1 "
                    r"with no eligible @entity",
                    part,
                )
                if scope is None or _AXES[scope[1]] not in axes or pay.report in _DISTINCT:
                    raise ValueError("Unrecognized rank qualification")
    return ties


def _parse(text: str, release: Release) -> tuple[list[str], _Minimum | None, bool, _Score, _Payment]:
    clauses = [s.strip() for s in re.split(r"[.?;]", text) if s.strip()]
    axes: list[str] = []
    minimum = None
    excess = False
    score = None
    pay = None
    tail = []
    for clause in clauses:
        prefix = _PARTITION.match(clause)
        if prefix:
            require(not axes and score is None)
            names = prefix[1].replace("calendar ", "").replace("each ", "").split(" and ")
            axes = [_AXES[key] for key in names]
            require(len(axes) == len(set(axes)) and not {"day", "month"} <= set(axes))
            require("region" not in axes or isinstance(release, RelatedRelease))
            # A parent has one region. Eligibility stated before any other partition
            # might instead refer to activity across multiple dates or locations.
            require(minimum is None or axes == ["region"])
            clause = clause[prefix.end() :]
        body = _scope(clause, axes)
        if score is None:
            test = _minimum(body, release)
            if test:
                require(minimum is None and test.field not in axes)
                minimum = test
            elif re.fullmatch(
                r"for each @entity , (?:add|sum|total) (?:the )?(?:signed )?@cents "
                r"(?:from|across|on) all (?:its )?@event(?: , regardless of (?:outcome|status) ,)? "
                r"and subtract (?:its |the )?@budget",
                body,
            ):
                require(not excess and isinstance(release, RelatedRelease))
                excess = True
            else:
                score = _score(body, minimum is not None, excess)
        elif pay is None and not body.startswith(("include ", "keep ")):
            pay = _payment(body, score, axes)
        else:
            tail.append(clause)
    if score is None or pay is None:
        raise ValueError("Incomplete rank")
    if isinstance(release, RelatedRelease) and not minimum:
        # A parent with no visible events may still win. Require participation
        # explicitly or through a partition that exists only on event rows.
        require(bool(set(axes) & {"day", "month", "area"}))
    require(_tail(tail, axes, excess, pay) or score.ties)
    return axes, minimum, excess, score, pay


def _all(parts: list[list]) -> list:
    return parts[0] if len(parts) == 1 else ["and", *parts]


def _total(metric: str, tests: list[list], derived: dict, key: str) -> list:
    if metric == "rows":
        return ["count_if", _all(tests)] if tests else ["count"]
    require(metric in ("units", "cents"))
    if not tests:
        return ["sum", metric]
    # Keep every SUM over a named column for the shared exact-width rule.
    derived[key] = ["if", _all(tests), metric, 0]
    return ["sum", key]


def _program(
    release: Release, axes: list[str], minimum: _Minimum | None, excess: bool, score: _Score, pay: _Payment
) -> dict:
    steps: list = []
    if "month" in axes:
        steps.append(["derive", {"v0": ["month", "day"]}])
    by = ["v0" if a == "month" else a for a in axes]
    keys = [*by, "entity"]
    scoring = [atom(score.status, release)] if score.status else []
    contributing = [atom(pay.status, release)] if pay.status else []
    if pay.boundary:
        require("day" not in axes)
        edge = "max" if pay.boundary == "last" else "min"
        # A first/last day includes all its events, even when several share a date.
        day = ["if", _all(scoring), "day"] if pay.relative != "eq" else "day"
        steps.append(["window", keys, {"v1": [edge, day]}])
        contributing.append([pay.relative, "day", "v1"])

    derived: dict = {}
    summary = {"v5": _total(score.metric, scoring, derived, "v2")}
    if pay.report not in _DISTINCT:
        summary["v6"] = _total(pay.report, contributing, derived, "v3")
    if derived:
        steps.append(["derive", derived])

    eligible: list[list] = []
    if minimum:
        require(minimum.field not in axes)
        field = minimum.field
        if field == "rows":
            summary["v4"] = ["count_if", atom(minimum.status, release)] if minimum.status else ["count"]
        elif minimum.status:
            summary["v4"] = ["distinct", ["if", atom(minimum.status, release), field]]
        else:
            summary["v4"] = ["distinct", field]
        eligible.append(["ge", "v4", minimum.n])
    if scoring and score.metric != "rows" and not (minimum and minimum.status == score.status):
        # An absent event type is not an observed zero, especially for signed amounts.
        summary["v7"] = ["count_if", _all(scoring)]
        eligible.append(["gt", "v7", 0])

    plan: dict = {}
    measure = "v5"
    if excess:
        require(isinstance(release, RelatedRelease) and set(axes) <= {"region"} and minimum is not None)
        # The parent amount appears exactly once, after detail aggregation.
        plan = {"grain": "parent", "before": steps, "rollup": summary}
        steps = [["derive", {"v8": ["sub", "v5", "budget"]}]]
        measure = "v8"
        eligible.append(["gt", measure, 0])
    else:
        if isinstance(release, RelatedRelease):
            plan["grain"] = "detail"
        steps.append(["group", keys, summary])

    # Ineligible competitors cannot win or match an eligible score by accident.
    # A null extreme (nobody eligible) matches no row.
    rank = ["if", _all(eligible), measure] if eligible else measure
    steps.append(["window", by, {"v9": [score.op, rank]}])
    steps.append(["filter", _all([*eligible, ["eq", measure, "v9"]])])
    require(len(steps) + len(plan.get("before", [])) <= 6)
    result = ["distinct", _DISTINCT[pay.report]] if pay.report in _DISTINCT else ["sum", "v6"]
    return dict(plan, steps=steps, result=result)


def build(text: str, release: Release, report: str) -> dict | None:
    """Propose an all-ties calculation only when every clause has a supported meaning."""
    try:
        require(type(text) is str and 0 < len(text) <= 3000)
        checked = _checked(release)
        axes, minimum, excess, score, pay = _parse(text, checked)
        require(pay.report == report)
        return _program(checked, axes, minimum, excess, score, pay)
    except ValueError:
        return None
