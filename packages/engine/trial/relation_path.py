"""Question decomposition for a local research candidate, with a separate model veto."""

from __future__ import annotations

import re
from dataclasses import replace

from sqlglot.errors import SqlglotError

from ontaix_engine.analytics.coverage import _lineage, missing_dependency
from ontaix_engine.analytics.scoped_draft import Release, _checked
from ontaix_engine.provider_json import decode_response
from trial import relation_groups, relation_rows, relation_time, semantic_path, semantic_rank, semantic_time
from trial.bound_path import _object
from trial.candidate_adapter import Decision
from trial.framework_compare import payload
from trial.integer_policy import envelope
from trial.portable_admission import assess
from trial.portable_path import _extra, _tried
from trial.portable_path import request as release_request
from trial.postgres_load import _sha
from trial.relation_program import compile_bound, widened
from trial.relation_terms import link, requested
from trial.semantic_terms import atom, terms
from trial.suggestion_catalog import compact


def _consistent(question: str, plan: dict, r: Release) -> bool:
    """Check all recognized nominal references, even if a parser consumed only a prefix."""
    compile_bound(plan, r)
    if missing_dependency(question, plan, r):
        return False
    text = link(question, r)
    if re.search(
        r"@r\d+ @area\b|@area (?:is |are |was |were )?(?:in|of|from|within) "
        r"(?:the )?(?:@region (?:of |named )?)?(?:either )?@r\d+\b",
        text,
    ):
        # A parent region is not the physical location of an event site.
        return False
    tokens = set(text.split())
    if "@area" in tokens and "@entity" not in tokens and re.search(r"@r\d+\b", text):
        return False
    if re.search(r"\b(?:was|were|is|are) @s\d+ and @s\d+\b(?! @event)", text):
        # A single outcome cannot satisfy two concurrent states. This differs
        # from a pool of e.g. completed and cancelled operations.
        return False
    used = _lineage(plan)
    named = {tuple(atom(token, r)[2]) for token in tokens if re.fullmatch(r"@[sar]\d+", token)}
    bound = {pair for pair in used.labels if pair[0] in {"state", "place", "zone"}}
    if bound != named:
        return False
    for role in ("units", "budget", "opened"):
        if "@" + role in tokens and role not in used.fields:
            return False
    if "@cents" in tokens and not {"cents", "budget"} & used.fields:
        return False
    return not ({"@note", "@flag"} & tokens and not {"note", "flag"} & used.fields)


_ERRORS = (ValueError, TypeError, KeyError, IndexError, RecursionError, SqlglotError)


def candidate(question: str, release: Release) -> dict | None:
    r = _checked(release)
    try:
        text = link(question, r)
        report = requested(question, text)
        if not report:
            return None
        if report in {"entities", "areas", "days", "parent"} and re.search(
            r"\b(?:and|but|with (?:an? )?@event) (?:was|were|is|are) (?:@s\d+\b|in @r\d+\b)", text
        ):
            return None
        # Ranking and elapsed spans need specific partitions. The two temporal readers
        # handle complementary forms including the original parent date field name.
        for parser, body in (
            (semantic_rank, text),
            (relation_time, text),
            (semantic_time, terms(question, r)),
            (relation_groups, text),
            (relation_rows, text),
        ):
            if parser is semantic_time and not (
                report == "days"
                and re.search(r"\b(?:elapsed|differences)\b", text)
                or "strictly after" in text
                and "strictly before" in text
                and " any " not in text
                and " or " not in text
            ):
                continue
            plan = parser.build(body, r, report)
            if plan is not None:
                return plan if _consistent(question, plan, r) else None
    except _ERRORS:
        return None
    return None


def request(question: str, release: Release) -> dict:
    body = release_request(question, release)
    messages = body["messages"]
    plan = candidate(question, release)
    messages[0]["content"] = semantic_path._INSTRUCTION
    choices = [
        _object(["missing"], missing=dict(type="string", minLength=1, maxLength=96)),
        _object(["skip"], skip={"const": True}),
    ]
    if plan is not None:
        messages[0]["content"] += semantic_path._VERIFY
        messages[-1]["content"] += "\nCandidate plan\n" + compact(plan)
        choices.insert(0, _object(["accept"], accept={"const": True}))
    else:
        messages[-1]["content"] += "\nNo candidate plan. Identify any missing business fact or skip."
    return dict(messages=messages, response_schema={"oneOf": choices})


def _unavailable(question: str, reason: str, r: Release) -> bool:
    """A spelling change cannot turn a released field into a missing fact."""
    if "@" in link(reason, r) or not semantic_path._gap(question, reason, r):
        return False
    phrase = re.escape(reason.casefold())
    return not re.search(
        r"\b(?:include|including|keep|retain|exclude|excluding) (?:any |all )?" + phrase + r"\b",
        question.casefold(),
    )


def decide(question: str, response: object, release: Release) -> Decision:
    r = _checked(release)
    request(question, r)
    # Keep one transport and rejection policy. The legacy reader must never
    # supply an accepted calculation from a different planner.
    raw = envelope(response)[0] if isinstance(response, dict) else None
    if (
        raw
        and isinstance(response, dict)
        and not _extra(response)
        and not any("accept" in {str(k).casefold() for k in obj} for obj in semantic_path._wrappers(response))
    ):
        digest = _sha(raw)
        try:
            choice = decode_response(raw)
            if type(choice) is dict and set(choice) == {"missing"}:
                reason = choice["missing"]
                if type(reason) is not str or _tried(raw):
                    return Decision("invalid", _tried(raw), digest)
                normalized = reason.replace("_", " ")
                if candidate(question, r) is not None or not _unavailable(question, normalized, r):
                    return Decision("blocked", False, digest)
                packet = payload(compact(dict(answerable=False, sql=None, missing=[normalized])))
                job = dict(question=question, arm="native", skip=None)
                return replace(assess(job, packet, None, r), digest=digest)
            if type(choice) is dict and set(choice) == {"accept"} and choice["accept"] is True:
                plan = candidate(question, r)
                if plan is None:
                    return Decision("blocked", True, digest)
                packet = payload(compact(dict(answerable=True, sql=widened(plan, r), missing=[])))
                job = dict(question=question, arm="native", skip=None)
                return replace(assess(job, packet, None, r), digest=digest)
        except _ERRORS:
            return Decision("invalid", semantic_path._accepted(raw) or _tried(raw), digest)
    prior = semantic_path.decide(question, response, r)
    if prior.sql or (prior.missing and candidate(question, r) is not None):
        return Decision("blocked", prior.attempted, prior.digest)
    return prior
