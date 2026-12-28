"""One optional, caller-budgeted revision after a structural rejection.

The model receives only a fixed stage hint and the original authorized request.
No prior response, diagnostic string, result or database interaction is used.
"""

from __future__ import annotations

from collections.abc import Callable

from ontaix_engine.analytics.calculation import _check_size, _Pipeline, checked_release
from ontaix_engine.analytics.calculation_planner import Proposal, propose, request
from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.provider_json import decode_response

_GUIDE = """
Rebuild the calculation from the question. Your first calculation failed validation.
Keep every requested condition. If a location, attribute or status is not in the release,
report it as missing. Never relax a filter to produce a valid plan.
Use fields directly as strings. Each expression is one array, including nested operators.
Status comparison shape: ["eq","status",["state","E"]] with a real listed one-letter code.
Area comparison shape: ["eq","area",["place","West"]] with a real permitted area.
"flag" itself is a boolean predicate for the named verified condition.
["exact","note","literal"] tests the entire note, including spaces, case and empty text.
It is false for null. ["null","note"] tests only absence. Negating exact includes null.
An arithmetic negative is ["sub",0,expression]. Use if for a conditional value.
Use just one global group with [] keys for an overall aggregate, or a window with []
to attach it to every row. Use distinct on a single field for unique items.
"""
_HINTS = {
    "filter": "Check filter scope. Each filter takes one boolean. Field names must still be present.",
    "group": "Check group outputs. Each v field needs one aggregate. Use count_if for a boolean predicate.",
    "derive": "Check derive outputs. Use each new name only in later steps.",
    "window": "Check window syntax. Partition keys are a list. Use lag with a positive integer offset.",
    "result": "Finish with count, count_if, sum or distinct. Compute maxima in a prior group.",
}


def revision(question: str, release: EventRelease, stage: str) -> dict:
    if type(stage) is not str or stage not in _HINTS:
        raise ValueError("Invalid revision stage")
    body = request(question, release)
    body["messages"][0]["content"] += _GUIDE + _HINTS[stage]
    return body


def _stage(raw: str | None, release: EventRelease) -> str | None:
    if not isinstance(raw, str) or not 1 <= len(raw) <= 12000:
        return None
    try:
        plan = decode_response(raw)
        if not isinstance(plan, dict) or set(plan) not in ({"result"}, {"steps", "result"}):
            return None
        _check_size(plan)
        steps = plan.get("steps", [])
        if not isinstance(steps, list) or len(steps) > 6:
            return None
        pipeline = _Pipeline(checked_release(release))
    except ValueError:
        return None
    pending = [plan]
    while pending:
        item = pending.pop()
        if isinstance(item, dict):
            pending.extend(item.values())
        elif isinstance(item, list):
            if item and item[0] in ("place", "state"):
                permitted = release.permitted_areas if item[0] == "place" else pipeline.states
                if len(item) != 2 or not isinstance(item[1], str) or item[1] not in permitted:
                    return None
            pending.extend(item)
    # Do not let a recoverable early mistake mask a later unknown step.
    for step in steps:
        if not isinstance(step, list) or not step or step[0] not in ("filter", "group", "derive", "window"):
            return None
    for index, step in enumerate(steps):
        try:
            pipeline.step(step, index)
        except ValueError:
            return step[0]
    return "result"


def propose_with_feedback(question: str, release: EventRelease, complete: Callable[[dict], str]) -> Proposal:
    """The caller authorizes the release and budgets each callback. Never runs a read."""
    raw: str | None = None

    def first(body: dict) -> str:
        nonlocal raw
        raw = complete(body)
        return raw

    initial = propose(question, release, first)
    if initial.route != "invalid":
        return initial
    stage = _stage(raw, release)
    if stage is None:
        return initial
    body = revision(question, release, stage)
    revised = propose(question, release, lambda _: complete(body))
    return Proposal(revised.route, initial.calls + revised.calls, revised.query, revised.detail)
