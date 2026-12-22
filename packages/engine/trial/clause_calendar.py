"""Bind event milestones and calendar buckets without fixed month lengths."""

from __future__ import annotations

import re

from ontaix_engine.analytics.coverage import missing_dependency
from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial.clause_program import prepare
from trial.relation_path import _ERRORS
from trial.relation_terms import link
from trial.role_path import _normalized
from trial.semantic_terms import atom

_HEAD = r"(?:how many|count)(?: distinct)? @entity "
_FIRST = r"(first|last|earliest|latest) (@s\d+)(?: @event)?"
_MILESTONES = re.compile(
    _HEAD
    + r"(?:were |was |had (?:a |their |the )?|whose )"
    + _FIRST
    + r" (?:between )?(\d+) (to|and) (\d+) (?:calendar )?days? (before|after) "
    r"(?:they were |it was |their |the )?" + _FIRST + r"(?: ,? ?inclusive)?"
)
_REQUEST = re.compile(
    _HEAD
    + r"(?:had |whose )(?:the |their )?"
    + _FIRST
    + r"(?: was| fell)? in (?:the )?(?:(next|previous|same) )?(?:calendar )?month "
    r"(?:(?:immediately |directly )?(after|before|as) )?(?:the |its |their )?(@opened|request month)"
)
_EDGES = re.compile(
    r"(?:in |for )?(?:how many|count)(?: distinct)? (?:calendar )?months (?:did |had )?"
    r"(@a\d+) @event (?:record|log|have|report) (more|fewer|less) (@units|@cents) "
    r"(?:in|during) the (first|last) (\d+) (?:calendar )?days?(?: of (?:each|the) month)? "
    r"than (?:in |during )?the (first|last) (\d+)(?: (?:calendar )?days?)?(?: of (?:each|the) month)?"
)


def _milestone(direction: str, status: str, r: Release) -> list:
    ordering = "min" if direction in ("first", "earliest") else "max"
    return [ordering, ["if", atom(status, r), "day"]]


def _milestones(m: re.Match, tail: str, r: Release) -> dict:
    left, code, a, sep, b, when, right, other = m.groups()
    if isinstance(r, RelatedRelease):
        require(m[0].split().count("@event") == 2)
    require((" between " in m[0]) == (sep == "and"))
    require(code != other and 0 <= int(a) <= int(b) <= 36600)
    labels = {"first": "earliest", "last": "latest"}
    common = labels.get(left, left)
    if tail:
        require(common == labels.get(right, right))
        require(
            bool(
                re.fullmatch(
                    rf"use the {common} (?:date|day) for each (?:step|status|outcome)"
                    r"(?: across all @area)?"
                    r"(?: and (?:exclude|skip) @entity missing either (?:step|status|outcome))?",
                    tail,
                )
            )
        )
    first, second = ("v1", "v0") if when == "after" else ("v0", "v1")
    return dict(
        report="entities",
        typed=dict(
            steps=[
                ["group", ["entity"], dict(v0=_milestone(left, code, r), v1=_milestone(right, other, r))],
                ["derive", dict(v2=["days", first, second])],
                ["filter", ["and", ["ge", "v2", int(a)], ["le", "v2", int(b)]]],
            ],
            result=["distinct", "entity"],
        ),
    )


def _request(m: re.Match, tail: str, r: Release) -> dict:
    require(isinstance(r, RelatedRelease) and "@event" in m[0].split())
    direction, status, adj, relation, reference = m.groups()
    if reference == "request month":
        require(isinstance(r, RelatedRelease) and r.parent_fields[1] == "request_day")
    relative = {"after": 1, "before": -1, "as": 0}
    label = {"next": 1, "previous": -1, "same": 0}
    require(relation in relative or adj in label)
    offset = relative[relation] if relation else label[adj]
    if adj:
        require(label[adj] == offset)
    require(relation != "as" or adj == "same")
    if tail:
        name = "earliest" if direction in ("earliest", "first") else "latest"
        calendar = r"(?: , count january as the month after december ,?)?" if offset == 1 else ""
        require(
            bool(
                re.fullmatch(
                    rf"use the {name} {status} (?:date|day) on each @entity"
                    + calendar
                    + rf"(?: and (?:skip|exclude) @entity with no {status} @event)?",
                    tail,
                )
            )
        )
    return dict(
        report="entities",
        typed=dict(
            grain="detail",
            steps=[
                ["group", ["entity", "opened"], dict(v0=_milestone(direction, status, r))],
                ["filter", ["eq", ["calendar_months", "opened", "v0"], offset]],
            ],
            result=["distinct", "entity"],
        ),
    )


def _edges(m: re.Match, tail: str, r: Release) -> dict:
    area, comparison, metric, side, a, other, b = m.groups()
    require(other != side and 1 <= int(a) <= 28 and 1 <= int(b) <= 28)
    if tail:
        require(a == b)
        require(
            bool(
                re.fullmatch(
                    r"compare totals separately for each year and month(?: , use the actual month end)?"
                    rf"(?: ,? and count a {a} day period with no @event as 0)?",
                    tail,
                )
            )
        )

    def take(which, n):
        start, end = (["month", "day"], "day") if which == "first" else ("day", ["month_end", "day"])
        return ["if", ["lt", ["days", start, end], int(n)], metric[1:], 0]

    compare = "gt" if comparison == "more" else "lt"
    return dict(
        report="months",
        typed=dict(
            steps=[
                ["filter", atom(area, r)],
                ["derive", dict(v0=["month", "day"], v1=take(side, a), v2=take(other, b))],
                ["group", ["v0"], dict(v3=["sum", "v1"], v4=["sum", "v2"])],
                ["filter", [compare, "v3", "v4"]],
            ],
            result=["distinct", "v0"],
        ),
    )


def propose(question: str, release: Release) -> dict | None:
    r = _checked(release)
    try:
        q = _normalized(question)
        text = link(q, r)
        body, *rest = re.split(r" [.?;] ", text.removesuffix(" .").removesuffix(" ?"))
        require(len(rest) <= 1)
        tail = rest[0] if rest else ""
        for pattern, build in [(_MILESTONES, _milestones), (_REQUEST, _request), (_EDGES, _edges)]:
            if m := pattern.fullmatch(body):
                result = build(m, tail, r)
                plan = result["typed"]
                if isinstance(r, RelatedRelease):
                    plan["grain"] = "detail"
                prepare(plan, r)
                require(not missing_dependency(q, plan, r))
                return result
    except _ERRORS:
        return None
    return None
