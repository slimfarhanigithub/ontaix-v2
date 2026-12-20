"""An opt-in planner. Only the data plane may authorize and execute a prepared read."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import Literal

from pydantic import Field

from ontaix_engine.analytics.compiler import Prepared, compile_query
from ontaix_engine.analytics.contracts import Contract, EventRelease, Selection
from ontaix_engine.analytics.planner import parse, request
from ontaix_engine.native.chat_model import ChatModelError

GUIDANCE = (
    "First verify that EVERY requested fact, event, attribute and filter is explicitly in this "
    "release. Never infer a different concept, a missing predicate, or a relationship from a "
    "plausible association. When any part is absent, give the missing noun, even for an otherwise "
    "valid count."
    "\n"
    "For an absolute count of distinct parents having at least one matching event, use mode rows "
    "and measure entities with the event condition. Both row thresholds can be used with any "
    "measure. Use rate ONLY if the question asks for a proportion, percentage or amount per base. "
    "Never invent a scale of one to count parents. Check the direction of each negative condition "
    "against the approved flag. Apply area restrictions before all other operations."
)


class ApprovedMetric(Contract):
    """Read model for an already-approved metric. Only a trusted caller supplies this registry."""

    identifier: str = Field(min_length=1)
    binding: str = Field(min_length=1)
    organization: str = Field(min_length=1)
    revision: str = Field(min_length=1)
    scope: str = Field(min_length=1)
    aliases: tuple[str, ...] = Field(min_length=1)
    selection: Selection


@dataclass(frozen=True)
class Decision:
    route: Literal["certified", "compiled", "missing", "ambiguous", "invalid", "unavailable"]
    calls: int
    query: Prepared | None = None
    metric_id: str | None = None
    missing: tuple[str, ...] = ()


def _normalize(text: str) -> str:
    return " ".join(text.casefold().split())


def _context(r: EventRelease) -> str:
    labels = ("ID", "Parent ID", "Day", "Status", "Quantity", "Cents", "Note", "Area", "Verified")
    types = ("bigint", "bigint", "date", "varchar", "bigint", "bigint", "varchar", "varchar", "boolean")
    lines = [f"Concept Event: table {r.table} key ({r.fields[0]})"]
    for field, name, kind in zip(r.fields, labels, types, strict=True):
        line = f"  - {name}: {field} {kind}"
        if field == r.fields[3]:
            line += "; states " + ", ".join(f"{n} = '{v}'" for n, v in r.states)
        lines.append(line)
    return "\n".join(lines)


def ask(
    question: str,
    release: EventRelease,
    organization: str,
    approved: Sequence[ApprovedMetric],
    complete: Callable[[dict], str],
    *,
    guided: bool = False,
) -> Decision:
    """Return a bound query or explicit failure. No SQL input, writes or automatic fallback."""
    if not organization.strip() or not question.strip() or len(question) > 4000:
        return Decision("invalid", 0)
    try:
        release = EventRelease.model_validate(release.model_dump())
    except ValueError:
        return Decision("invalid", 0)
    key = _normalize(question)
    scope = organization, release.revision, release.scope, release.table
    candidates = [
        m
        for m in approved
        if (m.organization, m.revision, m.scope, m.binding) == scope
        and any(_normalize(alias) == key for alias in m.aliases)
    ]
    if len(candidates) > 1:
        return Decision("ambiguous", 0)
    if candidates:
        metric = candidates[0]
        try:
            q = compile_query(metric.selection, release)
        except ValueError:
            return Decision("invalid", 0)
        return Decision("certified", 0, q, metric.identifier)
    body = request(question, _context(release), release)
    if guided:
        body["messages"][0]["content"] += "\n" + GUIDANCE
    try:
        raw = complete(body)
    except (ChatModelError, TimeoutError, ConnectionError):
        return Decision("unavailable", 1)
    reply = parse(raw, release)
    if "gap" in reply:
        return Decision("missing", 1, missing=tuple(reply["gap"]))
    if "selection" not in reply:
        return Decision("invalid", 1)
    return Decision("compiled", 1, compile_query(Selection.model_validate(reply["selection"]), release))
