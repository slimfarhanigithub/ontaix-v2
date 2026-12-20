"""Opt-in coverage review with at most one caller-budgeted structural or meaning repair."""

from __future__ import annotations

from collections.abc import Callable

from ontaix_engine.analytics import calculation_planner, ordered_events, related_planner
from ontaix_engine.analytics.calculation import compile_calculation
from ontaix_engine.analytics.calculation_planner import Proposal
from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.coverage import excluded, missing_dependency
from ontaix_engine.analytics.feedback import _stage
from ontaix_engine.analytics.related import RelatedRelease, compile_related
from ontaix_engine.native.chat_model import ChatModelError

_HINTS = {
    "comparison": (
        "Keep each required difference separate. Distinct tuples can share a component. "
        "For matched pairs, count candidates minus matches on either disallowed key plus the overlap."
    ),
    "condition": "Check all explicitly named states, flags and locations. Use them in active predicates.",
    "field": "A requested field appears absent. Recheck all measures, grouping and comparison fields.",
    "order": "Check the requested sort fields and directions. Keep the ID tie break and same-day order.",
    "partition": "Use the full requested group for a rank. Sorting by date does not reset a rank each day.",
}


def request(question: str, release: EventRelease | RelatedRelease, stage: str | None = None) -> dict:
    if stage is not None and type(stage) is not str:
        raise ValueError("Invalid correction")
    hint = _HINTS.get(stage) if stage is not None else None
    structure = None if hint else stage
    body = (
        related_planner.request(question, release, structure)
        if isinstance(release, RelatedRelease)
        else ordered_events.request(question, release, structure)
    )
    r = release.detail if isinstance(release, RelatedRelease) else release
    if excluded(question, r):
        raise ValueError("Invalid request")
    if hint:
        body["messages"][0]["content"] += "\nRebuild once. Preserve all requested constraints. " + hint
    return body


def review(question: str, release: EventRelease | RelatedRelease, raw: str | None) -> tuple[dict, str | None]:
    """Parse and compile first. Coverage can only veto an accepted calculation."""
    if isinstance(release, RelatedRelease):
        reply, stage = related_planner.parse(raw, release)
    else:
        reply = calculation_planner.parse(raw, release)
        stage = _stage(raw, release) if "failed" in reply else None
    if excluded(question, release.detail if isinstance(release, RelatedRelease) else release):
        return {"failed": "scope"}, None
    if "calculation" in reply:
        stage = missing_dependency(question, reply["calculation"], release)
        if stage:
            return {"failed": "coverage"}, stage
    return reply, stage


def propose(
    question: str, release: EventRelease | RelatedRelease, complete: Callable[[dict], str]
) -> Proposal:
    """Caller supplies an authorized scoped release and budgets each callback. Never runs a query."""
    stage = None
    for i in range(2):
        try:
            body = request(question, release, stage)
        except ValueError:
            return Proposal("invalid", i)
        try:
            raw = complete(body)
        except (ChatModelError, TimeoutError, ConnectionError):
            return Proposal("unavailable", i + 1)
        reply, stage = review(question, release, raw)
        if "calculation" in reply:
            plan = reply["calculation"]
            prepared = (
                compile_related(plan, release)
                if isinstance(release, RelatedRelease)
                else compile_calculation(plan, release)
            )
            return Proposal("compiled", i + 1, prepared)
        if "gap" in reply:
            return Proposal("missing", i + 1, detail=reply["gap"][0])
        if "unsupported" in reply:
            return Proposal("unsupported", i + 1, detail=reply["unsupported"])
        if stage is None:
            return Proposal("invalid", i + 1)
    return Proposal("invalid", 2)
