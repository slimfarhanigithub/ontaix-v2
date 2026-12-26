"""Compose conditional cardinality, grouping, comparison and calendar peaks."""

from __future__ import annotations

import re

from ontaix_engine.analytics.calculation import checked_release
from ontaix_engine.analytics.compiler import Prepared
from ontaix_engine.analytics.expressions import Term, require
from ontaix_engine.analytics.related import RelatedRelease, checked_related
from ontaix_engine.analytics.scoped_draft import Release, _checked
from trial import clause_program
from trial.portable_admission import eligible
from trial.relation_path import _ERRORS
from trial.relation_terms import link
from trial.role_binding import validate_filters
from trial.role_path import _normalized
from trial.semantic_terms import atom
from trial.typed_literal import materialize

# Keep the new DATE_TRUNC operation local to the one bounded count pipeline.
_WEEK = ["derive", {"v0": ["week", "day"]}]


class _Week(clause_program._Calendar):
    def expr(self, item: object) -> Term:
        if item == ["week", "day"]:
            value = self.expr("day").expect("date")
            return Term(
                f"DATE_TRUNC('week', {value.sql})", "date", f"Monday starting the week of {value.label}"
            )
        return super().expr(item)


class _WeeklyEvents(_Week, clause_program._CalendarEvents):
    pass


class _WeeklyParent(_Week, clause_program._CalendarRelated):
    pass


def _peak(unit, status, axis):
    return [
        ["filter", status],
        ["derive", dict(v0=[unit, "day"])],
        ["group", ["v0"], dict(v1=["distinct", axis])],
        ["group", [], dict(v2=["max", "v1"])],
    ]


def _weekly(plan):
    return _WEEK in plan["steps"]


def prepare(plan: dict, release: Release) -> Prepared:
    if not _weekly(plan):
        return clause_program.prepare(plan, release)
    r = _checked(release)
    validate_filters(plan, r)
    ev = r.detail if isinstance(r, RelatedRelease) else r
    require(plan["result"] == ["sum", "v2"])
    require(
        any(
            plan["steps"] == _peak("week", atom(f"@s{i}", r), axis)
            for i in range(len(ev.states))
            for axis in ("entity", "area")
        )
    )
    if isinstance(r, RelatedRelease):
        require(set(plan) == {"steps", "result", "grain"} and plan["grain"] == "detail")
        return _WeeklyParent(checked_related(r), None).build(plan)
    require(set(plan) == {"steps", "result"})
    source = _WeeklyEvents(checked_release(r))
    for n, step in enumerate(plan["steps"]):
        source.step(step, n)
    return source.result(plan)


def widened(plan: dict, release: Release) -> str:
    if _weekly(plan):
        # The only SUM has one row at most and the value is a count.
        return materialize(prepare(plan, release))
    return clause_program.widened(plan, release)


_PAIR = re.compile(
    r"(?:at |in )?how many (?:distinct )?(@area|@entity|dates|days) (?:did|had) "
    r"(more|fewer) (?:different|distinct|unique) (@entity|@area) (?:have |record |report )?"
    r"(?:an? )?(@s\d+) @event than (?:an? )?(@s\d+) @event"
)
_MAX = re.compile(
    r"what (?:is|was) the (?:largest|highest|maximum) number of (?:different|distinct|unique) "
    r"(@entity|@area) (?:reporting|recording|with|having) (?:an? )?(@s\d+)(?: @event)? "
    r"(?:in|during) any (?:1 |single )?(monday (?:to|through) sunday )?(?:calendar )?(week|month)"
)
_GROUP = {
    "@area": ("area", "areas"),
    "@entity": ("entity", "entities"),
    "dates": ("day", "days"),
    "days": ("day", "days"),
}


def options(question: str, release: Release) -> list[dict]:
    r = _checked(release)
    try:
        require(type(question) is str and 0 < len(question) <= 1500 and eligible(question, r))
        text = link(_normalized(question), r)
        main, *tail = re.split(r" [?.;] ", text.removesuffix(" ?").removesuffix(" ."))
        if m := _PAIR.fullmatch(main):
            require(m[1] != m[3] and m[4] != m[5])
            key, report = _GROUP[m[1]]
            axis = _GROUP[m[3]][0]
            if tail:
                require(
                    key != "day"
                    and tail == [f"count an {m[3]} in both groups if it had both statuses at that {m[1]}"]
                )

            def measure(token):
                return ["distinct", ["if", atom(token, r), axis]]

            op = "gt" if m[2] == "more" else "lt"
            steps = [["group", [key], dict(v0=measure(m[4]), v1=measure(m[5]))], ["filter", [op, "v0", "v1"]]]
            result = ["distinct", key]
            roles = dict(per=key, comparison=m[2] + " distinct " + axis + " IDs")
        elif m := _MAX.fullmatch(main):
            require(bool(m[3]) == (m[4] == "week"))
            require(not tail or tail == [f"return 0 if no {m[2]} were reported"])
            axis, report = _GROUP[m[1]]
            steps = _peak(m[4], atom(m[2], r), axis)
            result = ["sum", "v2"]
            roles = dict(per="calendar " + m[4], aggregate="peak distinct " + axis + " count")
        else:
            return []
        plan: dict = dict(steps=steps, result=result)
        if isinstance(r, RelatedRelease):
            plan["grain"] = "detail"
        prepare(plan, r)
        return [dict(typed=plan, report=report, roles=roles)]
    except _ERRORS:
        return []
