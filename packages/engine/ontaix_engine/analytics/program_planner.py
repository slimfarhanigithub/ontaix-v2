"""An optional two-attempt proposal path for event programs. Never reads data."""

from __future__ import annotations

from collections.abc import Callable

from ontaix_engine.analytics import review_planner
from ontaix_engine.analytics.calculation_planner import Proposal
from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.coverage import excluded, missing_dependency
from ontaix_engine.analytics.event_program import compile_program
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.native.chat_model import ChatModelError
from ontaix_engine.provider_json import decode_response

_PROGRAM = """
Choose the final counting unit, then identify the rows needed before filtering.
An active group has one or more eligible rows. A missing comparison need not be
a missing attribute. Use conditional aggregates to retain nonmatching rows.

Additional windows:
["at_event","first",predicate,"field"] returns the requested field at the earliest
matching row of the partition by day then ID. "last" reverses both. Use true for
any row. The field can be null. No match gives null. All rows remain available
for comparison. Use this on ungrouped events. To compare positions first compute
row asc, then at_event of that position in a second window.
After grouping to one row per partition and day, lag and lead may use day alone.
They skip inactive dates. Use range for calendar offsets instead.
For row_by, area and region can break ties lexically when present. Put all
dimensions that reset the rank in the partition. Use sort keys only for order.
For unique values first group by those fields, then rank within the desired group.
For a largest count, group and count before finding the maximum.

Additional final result ["shared_days",k] counts distinct unordered pairs of different
entities sharing a location on at least k distinct dates. A pair counts at most once
per date even at several locations. Use only filter steps before this result.
Use an integer k from 1 to 10000. Never substitute it for a count of event pairs.
For totals of event pairs in a calendar interval, range-count eligible partners per
row before filtering the starting rows. Subtract same-location counts if excluded.
"""

_PARENT = """
Only detail grain without parent_top supports shared_days.
Detail already has region and opened and can
group across parents. To select the first n parents BEFORE considering details,
optionally add "parent_top":["region","asc","asc",n] at detail grain. First argument
is region or all. The directions are for opening day then parent ID. n is an integer
1 to 10000. Even parents without a detail can take a position. Omit otherwise.
For totals including parents with no activity, use parent grain and rollup with
zero for empty sums. Then group the resulting parent values as needed.
"""


def request(question: str, release: EventRelease | RelatedRelease, stage: str | None = None) -> dict:
    body = review_planner.request(question, release, stage)
    system = body["messages"][0]
    system["content"] = (
        system["content"]
        .replace("Use numeric, date or ID fields.", "Use numeric, date, location or ID fields.")
        .replace(
            "Keep day and id for row, lag, lead and running.",
            "On raw events keep day and id for row, lag, lead and running.",
        )
    )
    system["content"] += _PROGRAM + (_PARENT if isinstance(release, RelatedRelease) else "")
    return body


def review(question: str, release: EventRelease | RelatedRelease, raw: str | None) -> tuple[dict, str | None]:
    r = release.detail if isinstance(release, RelatedRelease) else release
    if excluded(question, r):
        return {"failed": "scope"}, None
    if not isinstance(raw, str) or not 1 <= len(raw) <= 12000:
        return {"failed": "unusable"}, None
    try:
        obj = decode_response(raw)
        if not isinstance(obj, dict):
            return {"failed": "unusable"}, None
        if set(obj) in ({"missing"}, {"unsupported"}):
            return review_planner.review(question, release, raw)
        compile_program(obj, release)
    except ValueError:
        # Keep the existing conservative allowlist of repairable structural
        # failures. No new operation can create another correction path.
        old, stage = review_planner.review(question, release, raw)
        return {"failed": "unusable"}, stage if "failed" in old else None
    stage = missing_dependency(question, obj, release)
    if stage:
        return {"failed": "coverage"}, stage
    return {"calculation": obj}, None


def propose(
    question: str, release: EventRelease | RelatedRelease, complete: Callable[[dict], str]
) -> Proposal:
    """Budget each callback independently and verify policy and plan before execution."""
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
            return Proposal("compiled", i + 1, compile_program(reply["calculation"], release))
        if "gap" in reply:
            return Proposal("missing", i + 1, detail=reply["gap"][0])
        if "unsupported" in reply:
            return Proposal("unsupported", i + 1, detail=reply["unsupported"])
        if stage is None:
            return Proposal("invalid", i + 1)
    return Proposal("invalid", 2)
