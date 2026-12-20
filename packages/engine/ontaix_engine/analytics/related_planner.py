"""Bounded proposals over an approved parent and detail pair. No data-plane access."""

from __future__ import annotations

from collections.abc import Callable

from ontaix_engine.analytics import ordered_events
from ontaix_engine.analytics.calculation import _check_size
from ontaix_engine.analytics.calculation_planner import Proposal
from ontaix_engine.analytics.related import RelatedRelease, checked_related, compile_related, parts
from ontaix_engine.native.chat_model import ChatModelError
from ontaix_engine.native.native_engine import _definition, _state_text
from ontaix_engine.provider_json import decode_response

_SHAPE = """Choose the unit before computing. Return either
{"grain":"parent","before":[...],"rollup":{"v0":aggregate},"steps":[...],"result":aggregate}
or {"grain":"detail","steps":[...],"result":aggregate}. No SQL or extra keys. Omit unused lists.

The parent join keeps all parents, even those with no qualifying details.
Later "steps" may filter those parents to the requested subset.
Only "rollup" brings in detail values. Omit it for parent facts alone.
Optional "before" steps process detail rows before rollup. Any window or group here
must include "entity" in the keys. For row_by on ungrouped details, include "id"
to break ties. Each rollup aggregate uses the remaining details
of one parent. Counts and sums with none give zero, min and max give null.
After rollup only "entity" (parent ID), "opened" (parent date), "budget" (parent cents),
"region" (parent location), and the rollup outputs exist. Use only these in "steps"
and "result" at parent grain. Test a region with ["eq","region",["zone","Z"]]
using a permitted zone. Count or sum a parent's amount once, irrespective of detail count.
For a detail answer use "steps" and "result" on detail rows, with "opened" and "region"
also available. Never use "budget" at detail grain. Step limits cover both lists together.
The following nine roles are the detail fields in catalog order."""
_HINT = (
    "Rebuild after structural validation failed. Check grain, available fields, keys and output names "
    "at each stage. Keep all conditions."
)


def context(r: RelatedRelease) -> str:
    catalog = checked_related(r).catalog
    types = {(t.ref, c.name): c.type for t in catalog.tables for c in t.columns}
    lines = []
    for b in catalog.concepts:
        lines.append(
            f"Concept {b.concept}: table {b.table.qualified} key ({b.key[0]})" + _definition(b.description)
        )
        props = {p.column: p for p in catalog.properties if p.concept == b.concept}
        names = r.parent_fields if b.table.qualified == r.parent_table else r.detail.fields
        for field in names:
            p = props[field]
            detail = f" {types[b.table, p.column]}"
            if p.states:
                detail += "; states " + _state_text(p.states)
            lines.append(f"  - {p.property}: {p.column}{detail}{_definition(p.description)}")
    (link,) = catalog.relationships
    lines.extend(
        [
            "Joins:",
            f"  - {link.name}: {link.from_table.qualified}.{link.from_column} = "
            f"{link.to_table.qualified}.{link.to_column}",
        ]
    )
    return "\n".join(lines)


def glossary(r: RelatedRelease) -> str:
    key, day, amount, zone = r.parent_fields
    return (
        f"The parent table {r.parent_table} has one row per {r.detail.entity}. {key} is its unique ID, "
        f"{day} its opening day, {amount} its signed amount in cents, {zone} its region. "
        f"Permitted regions: {', '.join(r.permitted_zones)}. All parent fields are non-null. "
        "Each visible detail has a visible parent. A visible parent can have no details. "
        "Count each parent's own amount once, even with repeated detail rows. "
        f"Details in {r.detail.table}: " + r.detail.glossary()
    )


def request(question: str, release: RelatedRelease, stage: str | None = None) -> dict:
    r = checked_related(release)
    if stage not in (None, "structure"):
        raise ValueError("Invalid correction")
    body = ordered_events.request(question, r.detail)
    system = body["messages"][0]["content"]
    system = (
        system[: system.index("Otherwise return")]
        + _SHAPE
        + "\n"
        + system[system.index('"id" unique event ID') :]
    )
    system = system.replace(
        "include id before grouping", "include entity at parent grain or id at detail grain before grouping"
    )
    if stage is not None:
        system += "\n" + _HINT
    body["messages"][0]["content"] = system
    body["messages"][1]["content"] = "\n".join((context(r), glossary(r), question))
    return body


def _repairable(obj: dict, r: RelatedRelease) -> bool:
    try:
        parts(obj)
    except ValueError:
        return False
    pending = [obj]
    allowed = {
        "place": r.detail.permitted_areas,
        "zone": r.permitted_zones,
        "state": tuple(code for _, code in r.detail.states),
    }
    while pending:
        item = pending.pop()
        if isinstance(item, dict):
            pending.extend(item.values())
        elif isinstance(item, list):
            if (
                item
                and isinstance(item[0], str)
                and item[0] in allowed
                and (len(item) != 2 or item[1] not in allowed[item[0]])
            ):
                return False
            pending.extend(item)
    return True


def parse(raw: str | None, release: RelatedRelease) -> tuple[dict, str | None]:
    r = checked_related(release)
    invalid = {"failed": "unusable"}
    if not isinstance(raw, str) or not 1 <= len(raw) <= 12000:
        return invalid, None
    try:
        obj = decode_response(raw)
        if not isinstance(obj, dict):
            return invalid, None
        if set(obj) in ({"missing"}, {"unsupported"}):
            key, reason = next(iter(obj.items()))
            if isinstance(reason, str) and 1 <= len(reason.strip()) <= 512 and chr(0) not in reason:
                reason.encode("utf-8")
                return (
                    {"gap": [reason.strip()]} if key == "missing" else {"unsupported": reason.strip()}
                ), None
            return invalid, None
        _check_size(obj)
    except ValueError:
        return invalid, None
    try:
        compile_related(obj, r)
    except ValueError:
        return invalid, "structure" if _repairable(obj, r) else None
    return {"calculation": obj}, None


def propose(question: str, release: RelatedRelease, complete: Callable[[dict], str]) -> Proposal:
    """The caller authorizes the release and budgets each callback."""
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
        reply, stage = parse(raw, release)
        if "calculation" in reply:
            return Proposal("compiled", i + 1, compile_related(reply["calculation"], release))
        if "gap" in reply:
            return Proposal("missing", i + 1, detail=reply["gap"][0])
        if "unsupported" in reply:
            return Proposal("unsupported", i + 1, detail=reply["unsupported"])
        if stage is None:
            return Proposal("invalid", i + 1)
    return Proposal("invalid", 2)
