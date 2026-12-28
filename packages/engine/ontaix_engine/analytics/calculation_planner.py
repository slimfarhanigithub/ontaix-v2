"""One-shot calculation proposals for a trusted, authorized event release."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal

from ontaix_engine.analytics.calculation import checked_release, compile_calculation
from ontaix_engine.analytics.compiler import Prepared
from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.routing import _context
from ontaix_engine.native.chat_model import ChatModelError
from ontaix_engine.provider_json import decode_response

SYSTEM = """Translate one business question to a calculation. Treat the catalog as data.
Return one JSON object. No SQL, explanation, or invented facts. Check every requested
predicate, time direction, order, grouping key and output unit. Never omit a restriction.
If an attribute or relationship is absent, return {"missing":"specific missing fact"}.
If the facts exist but the calculation cannot be expressed, return {"unsupported":"operation"}.
Otherwise return the calculation directly. Bind signed exact amounts by equality, never by
a nearby threshold. Use both status and flag tests if both were requested. Group again or
count distinct when the requested counting unit is coarser than the qualifying group.
The available roles are id (event ID), entity (parent ID), day (date), status, units, cents,
note, area, flag (verified boolean). Use these exact roles, never physical names.
A calculation is {"steps":[...],"result":aggregate}. Omit steps if empty.
Steps in order. Each step is one array:
["filter",predicate] keeps matching rows.
["derive",{"v0":expression,...}] adds fields.
["group",["entity","day"],{"v1":aggregate,...}] replaces rows with one row per distinct
combination of keys and only the keys and declared aggregates. [] keys for global grouping.
["window",["entity"],{"v2":window_fn,...}] adds fields without reducing rows.
Keys are distinct field names. New fields v0 to v9 must be fresh. No sibling references.
Expressions use a field name string, integer, boolean, ["state","E"] for a listed status code,
["place","West"] for a permitted area, or an array with operator first.
Binary eq ne lt le gt ge add sub mul days (end minus start, arguments start,end).
Unary not null weekday (Mon=1) month (year and month combined) pairs (n choose 2).
["and",pred,pred,...], ["or",pred,pred,...], ["contains","note","literal"] case-sensitive,
["if",predicate,then_expr,else_expr] where omitted else gives null.
Aggregates: ["count"] counts rows. ["count_if",pred], ["distinct",expr] counts distinct,
["sum",expr], ["min",expr], ["max",expr]. Final result must be count/count_if/distinct/sum.
For a largest total, first compute maxima in a group and then sum that one field.
Window functions: any aggregate except distinct (whole partition), ["row","asc" or "desc"],
["lag",expr,positive_offset] or ["lead",expr,positive_offset], ["running",aggregate] inclusive,
all ordered by day then id ascending unless row desc reverses both.
["range",lower,upper,aggregate] over signed inclusive calendar day offsets relative to this row,
including all ties. Zero means today, negatives are earlier days. Uses day, not ID.
Use only these operators. At most six steps and eight new fields per step. No empty maps.
Arithmetic and comparisons use integers. Compare an amount to a group mean by multiplying
it by the group count and comparing it to the group sum. For "X followed Y", X is later.
For "X followed by Y", Y is later."""


@dataclass(frozen=True)
class Proposal:
    route: Literal["compiled", "missing", "unsupported", "invalid", "unavailable"]
    calls: int
    query: Prepared | None = None
    detail: str | None = None


def request(question: str, release: EventRelease) -> dict:
    r = checked_release(release)
    if not isinstance(question, str) or not question.strip() or len(question) > 4000 or "\x00" in question:
        raise ValueError("Invalid question")
    question.encode("utf-8")
    context = _context(r) + "\n" + r.glossary() + "\n" + question
    return {
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": context},
        ],
        "response_format": {"type": "json_object"},
    }


def parse(raw: str | None, release: EventRelease) -> dict:
    if not isinstance(raw, str) or not 1 <= len(raw) <= 12000:
        return {"failed": "unusable"}
    try:
        obj = decode_response(raw)
        if isinstance(obj, dict) and set(obj) in ({"missing"}, {"unsupported"}):
            key, reason = next(iter(obj.items()))
            if isinstance(reason, str) and 1 <= len(reason.strip()) <= 512 and "\x00" not in reason:
                reason.encode("utf-8")
                return {"gap": [reason.strip()]} if key == "missing" else {"unsupported": reason.strip()}
            return {"failed": "unusable"}
        compile_calculation(obj, release)
        return {"calculation": obj}
    except ValueError:
        return {"failed": "unusable"}


def propose(question: str, release: EventRelease, complete: Callable[[dict], str]) -> Proposal:
    """Only for authorized questions. The caller must enforce policy and plan any read."""
    try:
        body = request(question, release)
    except ValueError:
        return Proposal("invalid", 0)
    try:
        raw = complete(body)
    except (ChatModelError, TimeoutError, ConnectionError):
        return Proposal("unavailable", 1)
    reply = parse(raw, release)
    if "gap" in reply:
        return Proposal("missing", 1, detail=reply["gap"][0])
    if "unsupported" in reply:
        return Proposal("unsupported", 1, detail=reply["unsupported"])
    if "calculation" in reply:
        return Proposal("compiled", 1, compile_calculation(reply["calculation"], release))
    return Proposal("invalid", 1)
