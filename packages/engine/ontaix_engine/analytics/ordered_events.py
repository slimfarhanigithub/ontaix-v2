"""Optional drafting guidance for deterministic ordering and consecutive dates."""

from __future__ import annotations

from collections.abc import Callable

from ontaix_engine.analytics import guided_events
from ontaix_engine.analytics.calculation_planner import Proposal
from ontaix_engine.analytics.contracts import EventRelease

_ORDER = """
Two extra window functions. Use row only for chronological positions.
["row_by",["field","desc"],["id","asc"]] gives positions starting at 1 in the requested
order. Use 1 to 6 distinct [field,direction] pairs, directions asc or desc, nulls last.
Use numeric, date or ID fields. For ranks of totals or counts, group first and sort on
the resulting field. Never repeat a partition field in the sort. Together these fields
must include id before grouping, or all keys of the latest group after grouping.
Keep the requested tie order. Filter positions in the next step.
["day_run"] needs day only. It gives a local grouping key for consecutive calendar days.
Filter first, group by all partition keys plus the run key, then use ["distinct","day"]
for length. Duplicate dates count once. Use run keys only in key lists."""


def _extend(body: dict) -> dict:
    message = body["messages"][0]
    message["content"] = (
        message["content"].replace(
            "Keep date and id available for ordered functions.",
            "Keep day and id for row, lag, lead and running. Range needs day.",
        )
        + _ORDER
    )
    return body


def request(question: str, release: EventRelease, stage: str | None = None) -> dict:
    return _extend(guided_events.request(question, release, stage))


def propose(question: str, release: EventRelease, complete: Callable[[dict], str]) -> Proposal:
    """Use the original authorization and correction rules with the added window guidance."""
    return guided_events.propose(question, release, lambda body: complete(_extend(body)))
