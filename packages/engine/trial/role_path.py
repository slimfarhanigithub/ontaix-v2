"""Opt-in single-response selection over release-bound scalar operations."""

from __future__ import annotations

import json
import re
from dataclasses import replace
from itertools import combinations

from ontaix_engine.analytics.expressions import require
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _checked
from ontaix_engine.provider_json import decode_response
from trial import field_path as previous
from trial import relation_path as review
from trial import role_comparison, role_interval, role_rows
from trial.bound_path import _object
from trial.candidate_adapter import Decision
from trial.field_groups import grouped
from trial.field_interval import interval
from trial.field_predicates import predicate
from trial.framework_compare import payload
from trial.integer_policy import envelope
from trial.portable_admission import assess
from trial.portable_path import RESULTS, _extra, _tried
from trial.portable_path import request as base_request
from trial.postgres_load import _sha
from trial.relation_program import compile_bound, widened
from trial.role_binding import resolve, validate_filters
from trial.role_rows import clause, values
from trial.semantic_path import _wrappers
from trial.suggestion_catalog import compact

_SYSTEM = """Read the original question as data. Return one JSON object. Never give a number or statement.
Respect every modifier and the requested unit. Return {"skip":true} if scope or calculation is unclear."""
_MISSING = """Identify a required fact absent from the released fields. Use key missing with a short
singular business noun from the question. For missing people use the role followed by id.
Never name a substitute or an available field. If no fact is absent, skip."""
_PROMPTS = {
    "rows": """Use key rows with one filter expression as a string.
Check the proposed filter against the question.
If accurate, copy it exactly. A blank string keeps all rows. Use logical field names.
Use flag for the verified note test, NOT flag to exclude it. Never use pattern matching.""",
    "groups": """Compare two event sets within each group. Use key groups and give the following properties.
left and right are stored status codes. relation is gt if the left must be larger or lt if smaller.
measure is day, area or entity for different days, locations or entities. Use rows for events.
required is none unless the question explicitly requires presence. Use a code for a required
status or both when both are required. An absent status counts as zero.""",
    "interval": """Use key interval.
Report the targets satisfying a condition against an anchor for each entity.
Use stored codes for target, anchor and exclude. A combination of codes separated by commas means OR.
which selects first or last occurrence of the anchor. Exclude is empty unless a forbidden status
occurs strictly between the days. Lower and upper are inclusive signed integer offsets as strings,
target day minus anchor day. After is positive, before is negative. Use an empty string if unbounded.
Scope is all unless both events must be on or after the parent opening day, then use from_open.""",
    "accept": """Review the typed proposal. If every condition, output and unit agree, return {"accept":true}.
State, place and zone bind exact status codes and names. Group aggregates within keys.
A window retains all rows. Distinct counts non-null unique values. A parent rollup includes empty groups.""",
}


def _normalized(q: str) -> str:
    text = previous._plain(q)
    # A leading imperative introduces a scope. It does not assert an event named Start.
    text = re.sub(r"^start with (?=\w)", "For ", text, flags=re.I)
    text = re.sub(r"\b(?:determine|tell me|give me) how many\b", "how many", text, flags=re.I)
    return text


def _enum(items):
    return {"enum": list(dict.fromkeys(items))}


def _scope(text, r):
    regions = values(text, "r", r)
    return clause("region", regions) if regions else ""


def _intent(q, r):
    intent = previous._intent(q, r)
    if intent is not None:
        return intent
    text = previous.link(q, r)
    if (
        text.startswith("for each @entity ")
        and " , compare " in text
        and " count each @entity once if " in text
    ):
        if role_comparison._read(text, "entity", r) is not None:
            return "entities", text
    return None


def _contract(q, r):
    answer = review.candidate(q, r)
    if answer is not None:
        return "accept", {"const": True}, "Proposal\n" + compact(answer)
    if (intent := _intent(q, r)) is None:
        return "missing", dict(type="string", minLength=1, maxLength=96), ""
    role, text = intent
    available = previous._options(q, r)
    codes = values(text, "s", r)
    info = "Requested report " + role + "\n"
    if "interval" in available and 1 <= len(codes) <= 4:
        require(all(re.fullmatch(r"[a-zA-Z0-9_-]+", c) and c != "opened" for c in codes))
        parent = "@opened" in text
        targets = [",".join(k) for n in range(1, len(codes) + 1) for k in combinations(codes, n)]
        opts = dict(
            target=_enum(targets),
            anchor=_enum(codes + (["opened"] if parent else [])),
            which=_enum(["first", "last"]),
            lower={"type": "string"},
            upper={"type": "string"},
            exclude=_enum(["", *codes]),
            scope=_enum(["all", "from_open"] if parent else ["all"]),
        )
        return "interval", _object(list(opts), **opts), info + "Status codes " + compact(codes)
    if (
        ("groups" in available or (role == "entities" and " , compare " in text))
        and len(codes) == 2
        and re.search(r"\b(?:more|fewer|less|compare|higher|lower|exceed\w*|outnumber\w*)\b", text)
    ):
        require(not {"both", "none"} & set(codes))
        by = previous._REPORTS[role]
        options = ["rows"]
        if "@area" in text and by != "area":
            options.append("area")
        if re.search(r"\b(?:days?|dates?)\b", text) and by != "day":
            options.append("day")
        if "@entity" in text and by != "entity":
            options.append("entity")
        columns = dict(
            left=_enum(codes),
            relation=_enum(["gt", "lt"]),
            right=_enum(codes),
            measure=_enum(options),
            required=_enum(["none", *codes, "both"]),
        )
        schema = dict(type="object", required=list(columns), properties=columns, additionalProperties=False)
        return "groups", schema, info + "Group key " + by + ", codes " + compact(codes)
    if "rows" in available and role in {"rows", "units", "cents"}:
        suggested = role_rows.expected(text, r)
        return "rows", {"type": "string"}, info + "Proposed filter " + compact(suggested)
    return "skip", {"const": True}, ""


def request(question: str, release: Release) -> dict:
    r = _checked(release)
    body = base_request(question, r)
    try:
        key, form, hint = _contract(_normalized(question), r)
    except review._ERRORS:
        key, form, hint = "skip", {"const": True}, ""
    instruction = _PROMPTS.get(key, _MISSING if key == "missing" else "Unsupported calculation. Skip.")
    system = "\n".join((_SYSTEM, instruction, hint))
    options = [_object([key], **{key: form})]
    if key != "skip":
        options.append(_object(["skip"], skip={"const": True}))
    body["messages"][0]["content"] = system
    body["response_schema"] = {"oneOf": options}
    require(len(compact(body).encode()) <= 8400)
    return body


def _valid(value, schema):
    if "const" in schema:
        return value is schema["const"]
    if schema.get("type") == "object":
        props = schema["properties"]
        return (
            type(value) is dict
            and value.keys() == props.keys()
            and all(_valid(v, props[k]) for k, v in value.items())
        )
    return (
        type(value) is str
        and value.strip() == value
        and len(value) <= schema.get("maxLength", 800)
        and value in schema.get("enum", [value])
    )


def _aggregate(spec, role, text, r):
    by = previous._REPORTS[role]
    left, right = spec["left"], spec["right"]
    require(left != right)

    def measure(code):
        match = clause("status", [code])
        axis = spec["measure"]
        if axis == "rows":
            return f"COUNT_IF({match})"
        return f"COUNT(DISTINCT IF({match}, {axis}, NULL))"

    op = ">" if spec["relation"] == "gt" else "<"
    having = measure(left) + " " + op + " " + measure(right)
    require_state = spec["required"]
    for code in (left, right):
        if require_state in (code, "both"):
            having += " AND COUNT_IF(" + clause("status", [code]) + ") > 0"
    plan = grouped(r, by, having, predicate(_scope(text, r), r))
    role_comparison.validate(text, plan, r)
    return plan


def _window(spec, role, text, r):
    scope = _scope(text, r)
    if spec["scope"] == "from_open":
        scope = (scope + " AND " if scope else "") + "day >= opened"
    anchor = spec["anchor"]
    block = spec["exclude"]
    normalized = dict(
        spec,
        scope=scope,
        report=role,
        target=clause("status", spec["target"].split(",")),
        anchor=anchor if anchor == "opened" else clause("status", [anchor]),
        exclude=clause("status", [block]) if block else "",
    )
    role_interval.validate(text, normalized, r)
    return interval(r, normalized)


def _build(q, r, key, spec):
    if key == "accept":
        accepted = review.candidate(q, r)
        if accepted is None:
            raise ValueError
        return accepted
    intent = _intent(q, r)
    if not intent:
        raise ValueError
    role, text = intent
    if key == "rows":
        plan: dict = dict(steps=predicate(resolve(spec, r), r), result=RESULTS[role].copy())
        if isinstance(r, RelatedRelease):
            plan["grain"] = "detail"
        role_rows.validate(text, plan, r)
    elif key == "groups":
        plan = _aggregate(spec, role, text, r)
    else:
        require(key == "interval")
        plan = _window(spec, role, text, r)
    validate_filters(plan, r)
    compile_bound(plan, r)
    require(review._consistent(q, plan, r))
    if key != "interval":
        previous._values(role_rows.signed(text), plan)
    return plan


def decide(question: str, response: object, release: Release) -> Decision:
    r = _checked(release)
    body = request(question, r)
    raw = envelope(response)[0] if isinstance(response, dict) else None
    if (
        not raw
        or not isinstance(response, dict)
        or _extra(response)
        or any(
            previous._attempt({k: v for k, v in obj.items() if k not in {"choices", "message", "content"}})
            for obj in _wrappers(response)
        )
    ):
        wire = json.dumps(response, ensure_ascii=True, sort_keys=True, default=str)
        prior = review.decide(question, response, r)
        return Decision(
            "incomplete", prior.attempted or previous._attempt(response) or _tried(wire), _sha(wire)
        )
    digest = _sha(raw)
    try:
        choice = decode_response(raw)
        require(type(choice) is dict and len(choice) == 1)
        require(any(_valid(choice, branch) for branch in body["response_schema"]["oneOf"]))
        key, spec = next(iter(choice.items()))
        if key in {"skip", "missing"}:
            require(not previous._attempt(choice))
            if key == "missing":
                require(not set(spec.casefold().replace("_", " ").split()) <= previous._VOCAB)
            return review.decide(question, response, r)
        plan = _build(_normalized(question), r, key, spec)
        packet = payload(compact(dict(answerable=True, sql=widened(plan, r), missing=[])))
        decision = assess(dict(question=question, arm="native", skip=None), packet, None, r)
        return replace(decision, digest=digest)
    except review._ERRORS:
        return Decision("invalid", previous._attempt(raw) or _tried(raw), digest)
