"""Route a complete request to one validated typed calculation or a named refusal.

The model and authorizer see the original text. The recognizers may ignore
a leading request for information but cannot discard any subsequent condition.
The registered clause screen stays immutable for historical replay.
"""

from __future__ import annotations

import json
import re
from dataclasses import replace

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.scoped_draft import Release, _checked
from ontaix_engine.provider_json import decode_response
from trial import business_output, clause_path, clause_program, intent_gap, intent_legacy, mention_path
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

_ASK = r"(?:how many|how much|what(?:['’]s| is| are| was| were)|what total)"
_ACTION = (
    r"(?:count|sum|calculate|total|add up|give me|consider|looking|"
    r"at|for|on|in|across|within|among|during|over|by|from)"
)
_COURTESY = re.compile(
    rf"^(?:(?:please(?:,)? +|(?:could|can|would) you (?:please )?)(?=(?:{_ACTION}|{_ASK})\b)"
    rf"|(?:(?:(?:could|can|would) you (?:please )?|please )?(?:tell|show) (?:us|me)"
    rf"|(?:i|we)(?: would|['’]d) like to know|(?:i|we) (?:want|need) to know) +(?={_ASK}\b))",
    re.I | re.ASCII,
)


def _readable(question: str, r: Release) -> str:
    require(type(question) is str and 0 < len(question) <= 1500 and eligible(question, r))
    q = _COURTESY.sub("", question, count=1)
    require(q == question or eligible(q, r))
    return q


def candidate(question: str, release: Release) -> dict | None:
    r = _checked(release)
    try:
        q = _readable(question, r)
        checked = clause_path.candidate(q, r)
        if checked is not None:
            return checked
        if intent_legacy.recognized(q, r):
            return None
        bound = intent_legacy.propose(q, r)
        if bound is None:
            return None
        require(
            bound["report"] == intent_legacy.output(bound["typed"]) and bound["report"] in labels(r).values()
        )
        clause_program.prepare(bound["typed"], r)
        return bound
    except _ERRORS:
        return None


def labels(release: Release) -> dict[str, str]:
    return clause_path.labels(release) | {"total elapsed days across intervals": "elapsed"}


def unresolved(question: str, release: Release) -> tuple[str, ...]:
    r = _checked(release)
    try:
        q = _readable(question, r)
        return () if candidate(question, r) else intent_gap.names(q, r)
    except _ERRORS:
        return ()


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
intermediate calculations or ranking. Distinguish elapsed days from a count of dates.
A count of qualifying objects counts those objects.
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
        options = unresolved(question, r)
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
