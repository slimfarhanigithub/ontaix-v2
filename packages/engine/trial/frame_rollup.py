"""Bind nested scalar operations from local grain, measure and scope evidence.

The release owns the vocabulary. Each aggregation changes the grain of the
intermediate result. Unresolved restrictions or competing axes veto a proposal.
"""

from __future__ import annotations

import re

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.clause_program import prepare
from trial.portable_admission import eligible
from trial.relation_path import _ERRORS, _consistent
from trial.relation_terms import link
from trial.role_path import _normalized
from trial.semantic_terms import atom


def _words(text: str, allowed: str) -> None:
    require(set(text.split()) <= set(allowed.split()) | {".", ",", "?", ";"})


def _one(pattern: str, text: str) -> re.Match:
    (match,) = re.finditer(r"(?<!\S)(?:" + pattern + r")(?!\S)", text)
    return match


def _axis(text: str) -> str:
    (dimension,) = set(text.split()) & {"@entity", "@area"}
    require(bool(re.search(r"(?:each|their|per|every|the) " + dimension + r"\b", text)))
    return dimension[1:]


def _daily(by: str, measure: str, steps: list, result: str, operation: str, total: str) -> dict:
    # Events are grouped before any threshold, extrema or average.
    agg = ["count"] if measure == "rows" else ["sum", measure]
    typed = dict(steps=[["group", [by, "day"], dict(v0=agg)], *steps], result=["sum", result])
    roles = dict(per=by + " and day", measure=measure, operation=operation, total=total)
    return dict(report=measure, typed=typed, roles=roles)


def _mean(text: str) -> dict:
    # The denominator must be the observed dates of the same population.
    # No rounding or implicit expansion to calendar days is allowed.
    active = _one(
        r"(?:active|observed) days?|(?:using|use) only days (?:when it recorded|with) "
        r"(?:at least 1 )?@event|(?:ignore|exclude) days with (?:no|0) @event",
        text,
    )
    text = text[: active.start()] + " active " + text[active.end() :]
    _one(
        r"(?:how many|count)(?: all)? @event"
        r"(?: took place| occurred| happened| fell| were recorded)? on days",
        text,
    )
    by = _axis(text)
    comparison = _one(
        r"(more|fewer) @event than|(?:a )?(higher|lower) @event count than|"
        r"days (above|below)|(?:number of @event|@event count) (exceeded)",
        text,
    )
    direction = next(v for v in comparison.groups() if v)
    higher = direction in {"more", "higher", "above", "exceeded"}
    _one(r"mean|average", re.split(r"[?.;]", text[comparison.end() :], maxsplit=1)[0])
    require(not re.search(r"\b(?:mean|average) of\b", text))
    text = re.sub(r"\b(?:use the )?unrounded (?:average|mean)\b", "", text)
    text = re.sub(r"\b(?:and )?count (?:every|all) @event on qualifying days\b", "", text)
    _words(
        text,
        "for a the each per its own their it @entity @area @event daily active days using count "
        "how many took place occurred happened fell were recorded on when where handled logged had all "
        "mean average above below that than fewer more higher lower exceeded calculate number "
        "of only use over compare to",
    )
    # A day with n events qualifies exactly when n * active_days compares
    # favorably to the total event count. Return n for that day, not one.
    steps = [
        ["window", [by], dict(v1=["sum", "v0"], v2=["count"])],
        ["filter", ["gt" if higher else "lt", ["mul", "v0", "v2"], "v1"]],
    ]
    return _daily(
        by,
        "rows",
        steps,
        "v0",
        ("above" if higher else "below") + " own active day mean",
        "events on qualifying days",
    )


def _peak(text: str) -> dict:
    by = _axis(text)
    (measure,) = set(text.split()) & {"@cents", "@units"}
    peak = _one(
        r"(?:largest|highest|maximum|peak) daily (?:net|total|sum)(?: of)? (?:signed )?" + measure, text
    )
    text = text[: peak.start()] + " peak " + text[peak.end() :]
    limit = _one(r"(above|over|deduct|subtract) (\d{1,18}) " + measure, text)
    n = int(limit[2])
    if limit[1] in ("deduct", "subtract"):
        # Summing before subtracting would apply the allowance only once globally.
        require(
            text.index("peak") < limit.start() < text.index("floor at 0") < _one(r"sum|add up", text).start()
        )
    else:
        _one(r"portion|excess", text)
    _one(r"how many " + measure + r"|sum|add up", text)
    # Any explicitly repeated threshold must agree with the deduction.
    text = text[: limit.start()] + text[limit.end() :]
    text = text.replace("floor at 0", "")
    text = re.sub(r"(?<!\S)use 0 for @" + by + r" not exceeding the threshold\b", "", text)
    text = re.sub(
        r"(?<!\S)a @"
        + by
        + r" whose daily totals never exceed "
        + str(n)
        + " "
        + measure
        + r" contributes 0\b",
        "",
        text,
    )
    text = re.sub(r"(?<!\S)retaining the signs of the " + measure + r"\b", "", text)
    text = re.sub(r"(?<!\S)combine all @event for the same @" + by + r" and day\b", "", text)
    _words(
        text,
        "our reserve covers the portion of each @entity @area @cents @units "
        "peak total sum what is how many should we across in for find "
        "add up amounts counting only excess take its then all signed",
    )
    steps = [
        ["group", [by], dict(v1=["max", "v0"])],
        ["derive", dict(v2=["sub", "v1", n])],
        ["filter", ["gt", "v2", 0]],
    ]
    return _daily(
        by, measure[1:], steps, "v2", "maximum daily total", "sum of positive excesses over " + str(n)
    )


def _regional(text: str, r: RelatedRelease) -> dict:
    """Deduct each permitted parent's budget once, including empty parents."""
    _one(r"(?:for|compute|calculate) each @entity", text)
    _one(
        r"(?:group|total[l]?ing|(?:total|sum) (?:the )?differences) (?:within|by) (?:each |the )?@region",
        text,
    )
    positive = _one(r"(?:sum|add)(?: only)?(?: the)? positive (?:regional|@region) (?:totals|balances)", text)
    text = text[: positive.start()] + text[positive.end() :]
    (state,) = set(re.findall(r"@s\d+\b", text))
    amount = rf"(?:the sum of )?(?:its )?(?:net |signed )?{state} (?:@event )?@cents"
    budget = r"(?:(?:the|its) )?(?:signed )?@budget(?: once)?"
    diff = _one(rf"subtract {budget} from {amount}|{amount} (?:minus|less) {budget}", text)
    text = text[: diff.start()] + text[diff.end() :]
    empty = _one(
        rf"using 0 @cents for @entity without {state}(?: @event)?|"
        rf"include @entity with no {state} @event as 0 @cents|"
        r"treating missing @cents as 0",
        text,
    )
    text = text[: empty.start()] + text[empty.end() :]
    # A pooling clause may make the region boundary explicit in the request.
    text = re.sub(r"\b(?:only )?within the same @region\b", "", text)
    text = re.sub(r"\bif spare authori[sz]ation can cover other @entity\b", "", text)
    text = re.sub(r"\bwhat (?:combined |total )?(?:top up|amount) is (?:needed|required)\b", "", text)
    _words(
        text,
        "for each @entity @region compute calculate sum the differences within by then "
        "group and in @cents before totaling totalling total",
    )
    plan = dict(
        grain="parent",
        before=[["filter", atom(state, r)]],
        rollup=dict(v0=["sum", "cents"]),
        steps=[
            ["derive", dict(v1=["sub", "v0", "budget"])],
            ["group", ["region"], dict(v2=["sum", "v1"])],
            ["filter", ["gt", "v2", 0]],
        ],
        result=["sum", "v2"],
    )
    state_name = r.detail.states[int(state[2:])][0]
    return dict(
        report="cents",
        typed=plan,
        roles=dict(
            per="parent then region",
            measure=state_name + " cents",
            operation="subtract each parent amount once",
            total="sum of positive regional balances",
        ),
    )


def options(question: str, release: Release) -> list[dict]:
    try:
        r = _checked(release)
        require(type(question) is str and 0 < len(question) <= 1500 and eligible(question, r))
        q = _normalized(question)
        text = link(q, r)
        require(len(text.split()) <= 180)
        text = re.sub(
            r"^for (?:a|the|our) (?:workload|volume|activity) (?:review|report|analysis) , ", "", text
        )
        if re.search(r"\b(?:mean|average)\b", text):
            if "@entity" in text:
                text = re.sub(r" , combining all @area(?= [?.;]|$)", "", text)
            require(not re.search(r"\ball @(?:entity|area)\b", text))
            require(
                bool(
                    re.search(
                        r"\b(?:each|its|their own|the @(?:entity|area) (?:daily )?(?:mean|average))\b", text
                    )
                )
            )
        elif "@entity" in text:
            text = re.sub(r"\b(?:combining all|across(?: all)?) @area\b", "", text)
        text = " ".join(text.split())
        if isinstance(r, RelatedRelease) and "@budget" in text:
            chosen = _regional(text, r)
        else:
            chosen = _mean(text) if re.search(r"\b(?:mean|average)\b", text) else _peak(text)
            if isinstance(r, RelatedRelease):
                chosen["typed"]["grain"] = "detail"
        plan = chosen["typed"]
        require(_consistent(q, plan, r))
        prepare(plan, r)
        return [chosen]
    except _ERRORS:
        return []
