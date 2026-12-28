"""Ask one model to review a proposed result unit or name an unavailable dependency.

Only a complete typed calculation that survived conflict and scope checks can
produce a query. The same scalar admission path still checks the compiled form.
"""

from __future__ import annotations

import json
from dataclasses import replace

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.scoped_draft import Release, _checked
from ontaix_engine.provider_json import decode_response
from trial import (
    business_output,
    clause_calendar,
    clause_gaps,
    clause_groups,
    clause_program,
    clause_ranges,
    clause_rank,
    mention_path,
    subject_output,
)
from trial.bound_path import _object
from trial.candidate_adapter import Decision
from trial.clause_wire import single_channel
from trial.framework_compare import payload
from trial.integer_policy import envelope
from trial.portable_admission import assess, eligible
from trial.portable_path import _extra
from trial.portable_path import request as base_request
from trial.postgres_load import _sha
from trial.relation_path import _ERRORS
from trial.role_path import _valid
from trial.suggestion_catalog import compact


def output(plan: dict) -> str | None:
    """Track only unambiguous units from trusted, separately typed projections."""
    units: dict[str, str | None] = dict(
        cents="cents", budget="cents", units="units", entity="entities", area="areas", day="days"
    )

    def unit(node) -> str | None:
        match node:
            case str() as key:
                return units.get(key)
            case ["if", _, yes, 0] | ["if", _, yes] | ["sum", yes]:
                return unit(yes)
            case ["if", _, a, b] | ["add" | "sub", a, b]:
                left = unit(a)
                return left if left == unit(b) else None
            case ["count_if", _]:
                return "rows"
            case ["month", "day"]:
                return "months"
        return None

    grouped = plan.get("grain") == "parent"
    for fields in [plan.get("rollup", {})] + [s[-1] for s in plan["steps"] if s[0] != "filter"]:
        units.update({k: unit(v) for k, v in fields.items()})
    grouped = grouped or any(s[0] == "group" for s in plan["steps"])
    match plan["result"]:
        case ["count"]:
            return None if grouped else "rows"
        case ["distinct", field]:
            name = unit(field)
            return name if name in {"months", "days", "entities", "areas"} else None
        case ["sum", field]:
            name = unit(field)
            return name if name in {"units", "cents", "rows"} else None
    return None


def candidate(question: str, release: Release) -> dict | None:
    r = _checked(release)
    try:
        require(type(question) is str and 0 < len(question) <= 1500 and eligible(question, r))
        matches = []
        for reader in clause_ranges, clause_groups, clause_calendar, clause_rank:
            found = reader.propose(question, r)
            if found:
                require(found["report"] == output(found["typed"]))
                matches.append(found)
        previous = subject_output.candidate(question, r)
        if previous:
            matches.append(previous)
        if not matches or any(compact(m) != compact(matches[0]) for m in matches[1:]):
            return None
        clause_program.prepare(matches[0]["typed"], r)
        return matches[0]
    except _ERRORS:
        return None


def labels(release: Release) -> dict[str, str]:
    return business_output.labels(release) | {"number of distinct calendar months": "months"}


def unresolved(question: str, release: Release) -> tuple[str, ...]:
    r = _checked(release)
    if not eligible(question, r) or candidate(question, r):
        return ()
    return clause_gaps.names(question, r)


def _body(question: str, r: Release, selected: dict | None) -> dict:
    body = base_request(question, r)
    messages = body["messages"]
    details, raw = messages[-1]["content"].rsplit("\n", 1)
    metadata = json.loads(raw)
    require(metadata.pop("question") == question)
    parts = [details, compact(metadata)]
    if selected:
        choices = labels(r)
        proposed = next(label for label, role in choices.items() if role == selected["report"])
        task = """Review the proposed calculation against the exact business question.
If its population, conditions, timing, grouping or output are wrong, use missing with
an empty string. In this calculation units means the released quantity. A difference
in cents is a monetary result. Never perform the arithmetic yourself.
Choose the label for what the final answer measures. Ignore units used only in filters,
intermediate calculations or ranking. A count of qualifying objects counts those objects.
For a derived net amount, choose the monetary total. For a quantity, choose its quantity total.
Use report with an exact label. Use missing with an empty string if no listed measure fits."""
        forms = [
            _object(["report"], report=dict(enum=sorted(choices))),
            _object(["missing"], missing=dict(enum=[""])),
        ]
        parts.append("Available measures\n- " + "\n- ".join(sorted(choices)))
        parts.append("Proposed calculation\n" + clause_program.prepare(selected["typed"], r).explanation)
        parts.append("Suggested final measure for review\n" + proposed)
    else:
        task = """Identify an absent business dependency required by the question.
Select its exact name from the possible missing facts. Use missing with an empty string
if no listed dependency is essential."""
        options = clause_gaps.names(question, r)
        forms = [_object(["missing"], missing=dict(enum=[*options, ""]))]
        parts.append("Possible missing facts\n" + compact(options))
    messages[0]["content"] = task + "\n" + business_output._SHARED
    messages[-1]["content"] = "\n\n".join([*parts, "Business question\n" + question])
    body["response_schema"] = {"oneOf": forms}
    require(len(compact(body).encode()) <= 8400)
    return body


def request(question: str, release: Release) -> dict:
    r = _checked(release)
    return _body(question, r, candidate(question, r))


def decide(question: str, response: object, release: Release) -> Decision:
    r = _checked(release)
    selected = candidate(question, r)
    body = _body(question, r, selected)
    if not single_channel(response):
        wire = json.dumps(response, ensure_ascii=True, sort_keys=True, default=str)
        return Decision("incomplete", True, _sha(wire))
    raw, failure = envelope(response) if isinstance(response, dict) else (None, None)
    if (
        not raw
        or not isinstance(response, dict)
        or business_output._extra_content(response)
        or _extra(response)
        or any(mention_path._embedded(m) for m in mention_path._metadata(response))
    ):
        wire = json.dumps(response, ensure_ascii=True, sort_keys=True, default=str)
        attempted = (
            business_output._extra_content(response)
            or mention_path._embedded(response)
            or mention_path._attempt(wire)
            or bool(failure and failure.get("attempted"))
        )
        return Decision("incomplete", attempted, _sha(wire))
    digest = _sha(raw)
    try:
        obj = decode_response(raw)
        require(type(obj) is dict and len(obj) == 1)
        require(any(_valid(obj, branch) for branch in body["response_schema"]["oneOf"]))
        if "missing" in obj:
            if obj["missing"] == "":
                return Decision("blocked", False, digest)
            require(selected is None and not mention_path._attempt(obj))
            packet = dict(answerable=False, sql=None, missing=[obj["missing"]])
        else:
            require(selected is not None)
            if not selected or labels(r)[str(obj["report"])] != selected["report"]:
                return Decision("blocked", True, digest)
            sql = clause_program.widened(selected["typed"], r)
            packet = dict(answerable=True, sql=sql, missing=[])
        job = dict(question=question, arm="native", skip=None)
        checked = assess(job, payload(compact(packet)), None, r)
        return replace(checked, digest=digest)
    except _ERRORS:
        return Decision("invalid", mention_path._attempt(raw) or mention_path._embedded(raw), digest)
