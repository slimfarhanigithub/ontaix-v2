"""Construct bounded combinations of a calendar bucket, population and two milestones."""

from __future__ import annotations

import re

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.clause_program import prepare
from trial.portable_admission import eligible
from trial.relation_path import _ERRORS
from trial.relation_terms import link
from trial.role_path import _normalized
from trial.semantic_terms import atom

# All modifiers remaining after extraction must be accounted for. A label in
# another clause cannot be silently rebound to the first predicate.
_BASE = set(
    "the of on in at a an and with for during each their its had have that did where which to ? . , ;".split()
)
_COUNT = r"(?:how many|count)(?: the| distinct| different| unique)*(?: calendar)? "
_END = r"(?:the )?last (?:calendar )?day of (?:a|the|each) month"
_START = r"(?:the )?first (?:calendar )?day of (?:the )?(?:following|next) month"
_ONCE = r"count (?:a|each) @entity (?:only )?once"
_TAILS = {
    "adjacent": (_ONCE + r"(?: , even if it made that turnaround more than once)?",),
    "week": (
        r"weekdays (?:run|are) monday (?:through|to) friday",
        r"count (?:the )?same month in different years separately",
        r"treat (?:each|every) year separately",
    ),
    "cohort": (
        r"each @entity opening day is its @opened",
        _ONCE + r"(?: , even if several @event @s\d+ that day)?",
    ),
}


def _residual(text: str, allowed: str, patterns: tuple[str, ...] = ()):
    for pattern in patterns:
        text = re.sub(r"(?<!\S)(?:" + pattern + r")(?!\S)", " ", text, count=1)
    require(set(text.split()) <= _BASE | set(allowed.split()))


def _only(text, pattern):
    (found,) = re.finditer(pattern, text)
    return found


def _finish(r: Release, report: str, plan: dict, **roles):
    if isinstance(r, RelatedRelease):
        plan.setdefault("grain", "detail")
    prepare(plan, r)
    return dict(report=report, typed=plan, roles=roles)


def _site(body: str, r: Release) -> tuple[str, list]:
    hits = re.findall(r"@a\d+", body)
    if not hits:
        return "", []
    (token,) = hits
    return token, [["filter", atom(token, r)]]


def _adjacent(body: str, r: Release):
    """Lag over observed entity dates, plus a calendar adjacency test to reject gaps."""
    token, steps = _site(body, r)
    count = _only(body, _COUNT + "@entity ")
    end = _only(body, _END)
    start = _only(body, _START)
    first, second = re.finditer(r"@s\d+", body)
    joint = _only(body, r" (?:and|then|followed by) ")
    require(count.end() <= first.start() < end.start() < joint.start() < second.start() < start.start())
    if token:
        require(body.index(token) < first.start())
    _residual(
        body,
        "@event were was",
        (
            count[0].strip(),
            end[0],
            start[0],
            joint[0].strip(),
            first[0],
            second[0],
            *([token] if token else []),
        ),
    )
    steps.extend(
        [
            [
                "group",
                ["entity", "day"],
                dict(v0=["count_if", atom(first[0], r)], v1=["count_if", atom(second[0], r)]),
            ],
            ["window", ["entity"], dict(v2=["lag", "day", 1], v3=["lag", "v0", 1])],
            [
                "filter",
                [
                    "and",
                    ["gt", "v3", 0],
                    ["gt", "v1", 0],
                    ["eq", ["days", "v2", "day"], 1],
                    ["eq", "day", ["month", "day"]],
                ],
            ],
        ]
    )
    return _finish(
        r,
        "entities",
        dict(steps=steps, result=["distinct", "entity"]),
        period="consecutive dates across a month boundary",
        group="entity",
        total="distinct entities",
    )


def _week(body: str, r: Release):
    """Two separate presence thresholds in a year-month, applied after source filters."""
    token, steps = _site(body, r)
    head = _only(body, _COUNT + "months ")
    code = _only(body, r"@s\d+")
    joint = _only(body, r" and ")
    require(code.start() < joint.start() and (not token or body.index(token) < joint.start()))
    require("@entity" not in body)
    condition = atom(code[0], r)
    if token:
        condition = ["and", steps[0][1], condition]
    steps = [["filter", condition]]
    events = {}
    bounds = []
    for i, part in enumerate(body.split(" and "), 1):
        day = _only(part, r"\b(weekday|weekend)s?\b")
        op = "le" if day[1] == "weekday" else "gt"
        events["v" + str(i)] = ["count_if", [op, ["weekday", "day"], 5]]
        limit = re.search(r"\bat least ([1-9]\d{0,6})\b", part)
        value = int(limit[1]) if limit else 1
        bounds.append(["ge", "v" + str(i), value])
        if limit:
            require(limit.start() < day.start())
            if value > 1:
                require(" on " in part[limit.end() : day.start()])
        _residual(
            part,
            "record recorded saw logging logged @event",
            (head[0].strip(), code[0], day[0], *([token] if token else []), *([limit[0]] if limit else [])),
        )
    require(events["v1"] != events["v2"])
    steps.extend(
        [["derive", dict(v0=["month", "day"])], ["group", ["v0"], events], ["filter", ["and", *bounds]]]
    )
    return _finish(
        r,
        "months",
        dict(steps=steps, result=["distinct", "v0"]),
        period="calendar year and month",
        groups="weekday and weekend",
        total="qualifying months",
    )


def _cohort(body: str, r: Release, tails: list[str]):
    """The anchor must use all visible parents, including those without events."""
    require(isinstance(r, RelatedRelease))
    span = _only(
        body,
        r"([1-9]\d{0,4}) (?:calendar )?days (?:starting|beginning) "
        r"(?:with|on) (?:the )?earliest (?:observed )?@opened",
    )
    target = _only(body, r"(first|last|earliest|latest) (?:observed )?(@s\d+) @event")
    gap = _only(body, r"exactly (\d{1,5}) (?:calendar )?days? (after|before) (opening|@opened)")
    require(span.start() < target.start() < gap.start() and int(span[1]) <= 36600)
    require(re.search(r"\b(?:how many|count)\b", body) is not None and "@entity" in body)
    _residual(body, "@entity opened how many count were was fell among", (span[0], target[0], gap[0]))
    for clause in list(tails):
        if "fortnight" in clause:
            require(int(span[1]) == 14 and clause == f"the {target[2]} may fall outside the fortnight")
            tails.remove(clause)
        else:
            require(all(code == target[2] for code in re.findall(r"@s\d+", clause)))
    fn = "min" if target[1] in ("first", "earliest") else "max"
    distance = int(gap[1]) * (1 if gap[2] == "after" else -1)
    plan = dict(
        grain="parent",
        rollup=dict(v0=[fn, ["if", atom(target[2], r), "day"]]),
        steps=[
            ["window", [], dict(v1=["min", "opened"])],
            [
                "filter",
                [
                    "and",
                    ["lt", ["days", "v1", "opened"], int(span[1])],
                    ["eq", ["days", "opened", "v0"], distance],
                ],
            ],
        ],
        result=["distinct", "entity"],
    )
    return _finish(
        r, "entities", plan, period=f"first {span[1]} opening days", anchor=target[1], offset=str(distance)
    )


def _balances(text: str, r: Release):
    """Close each entity's interval once before netting within each requested ledger."""
    event = r.detail if isinstance(r, RelatedRelease) else r
    begin = _only(
        text, r"first (?:day )?(?:(?:a |an )?@note contained a line reading exactly hold|@flag|@s\d+)"
    )
    close = _only(text, r"first strictly later day (?:the |that )?@entity (?:was |had )?(@s\d+)")
    require(begin.end() < close.start())
    raw = begin[0].split()[-1]
    if raw == "hold":
        require(event.definition == "line")
    opening = atom(raw, r) if raw.startswith("@s") else "flag"
    word = "hold" if raw == "hold" else raw
    cut = _only(
        text,
        rf"from (the day after )?(?:the )?{word}(?: day)? (through|until) "
        rf"(?:that |the )?{close[1]} day (inclusive|exclusive)",
    )
    require(close.end() < cut.start())
    require(cut[2] == "through" and cut[3] == "inclusive" or cut[2] == "until" and cut[3] == "exclusive")
    start = "gt" if cut[1] else "ge"
    stop = "le" if cut[3] == "inclusive" else "lt"
    scope = _only(text, r"(?:separately )?for each @entity( and @area)?(?= [.;])")
    keys = ["entity", "area"] if scope[1] else ["entity"]
    amount = _only(text, r"(?:total|sum|add up) all (?:signed |net )?(?:@event )?(@cents|costs|@units)")
    require(cut.end() < amount.start() < scope.start())
    if amount[1] == "costs":
        require("cost" in event.fields[5].split("_"))
    unit = "units" if amount[1] == "@units" else "cents"
    final = _only(
        text,
        rf"(?:what (?:reserve in )?@{unit} (?:would cover )?|how many @{unit} (?:are "
        r")?)?(?:the )?sum of (?:just |only )?(?:the )?(positive|negative) balances",
    )
    require(scope.end() < final.start())
    sign = "gt" if final[1] == "positive" else "lt"
    _residual(
        text,
        "find @area",
        (
            begin[0],
            close[0],
            cut[0],
            scope[0],
            amount[0],
            final[0],
            "for each @entity ,",
            "skip @entity missing either day",
            "at any @area",
        ),
    )
    plan = dict(
        steps=[
            ["window", ["entity"], dict(v0=["min", ["if", opening, "day"]])],
            [
                "window",
                ["entity"],
                dict(v1=["min", ["if", ["and", atom(close[1], r), ["gt", "day", "v0"]], "day"]]),
            ],
            ["filter", ["and", [start, "day", "v0"], [stop, "day", "v1"]]],
            ["group", keys, dict(v2=["sum", unit])],
            ["filter", [sign, "v2", 0]],
        ],
        result=["sum", "v2"],
    )
    return _finish(
        r,
        unit,
        plan,
        period="first marker to first later close",
        per=" and ".join(keys),
        total=final[1] + " net balances",
    )


def options(question: str, release: Release) -> list[dict]:
    r = _checked(release)
    try:
        require(eligible(question, r))
        source = re.sub(
            r"\bdays starting (?=(?:with|on) (?:the )?earliest )",
            "days beginning ",
            _normalized(question),
            flags=re.I,
        )
        text = link(source, r)
        body, *tails = re.split(r" [?.;] ", text.removesuffix(" ?").removesuffix(" ."))
        if "balances" in text:
            return [_balances(text, r)]
        if "weekend" in body:
            mode = "week"
            choice = _week(body, r)
        elif "@opened" in body:
            mode = "cohort"
            choice = _cohort(body, r, tails)
        elif "month" in body:
            mode = "adjacent"
            choice = _adjacent(body, r)
        else:
            return []
        for tail in tails:
            require(any(re.fullmatch(pattern, tail) for pattern in _TAILS[mode]))
        return [choice]
    except _ERRORS:
        return []
