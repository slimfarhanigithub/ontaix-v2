"""Evaluate one completed transport response offline. Never authorize a read."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Literal

from ontaix_engine.analytics.active_weeks import draft_week_report
from ontaix_engine.analytics.concise_draft import draft_concise_report
from ontaix_engine.analytics.derived_sums import draft_derived_report
from ontaix_engine.analytics.exact_means import draft_mean_report
from ontaix_engine.analytics.exact_spreads import draft_spread_report
from ontaix_engine.analytics.filtered_windows import draft_filtered_report
from ontaix_engine.analytics.integer_products import draft_product_report
from ontaix_engine.analytics.projected_percentages import draft_projected_report
from ontaix_engine.analytics.scoped_draft import location_gap
from ontaix_engine.analytics.scoped_labels import draft_label_report
from ontaix_engine.analytics.wide_ranking import draft_ratio_report
from ontaix_engine.analytics.wide_sums import draft_sum_report
from ontaix_engine.models.draft import DraftedQuery
from ontaix_engine.provider_json import decode_response
from trial import concise_requests
from trial import integer_requests as study
from trial.integer_policy import _numeric_reason, _parsed, attempt, envelope, screen
from trial.meter_reader import Replay
from trial.postgres_load import _check, _sha
from trial.rank_preflight import Guard, own
from trial.suggestion_catalog import compact


@dataclass(frozen=True)
class Decision:
    kind: Literal["sql", "gap", "invalid", "incomplete", "blocked"]
    attempted: bool
    digest: str
    sql: str | None = None
    proposed: str | None = None
    missing: tuple[str, ...] = ()


def _answer_in_gap(text: str) -> bool:
    return _numeric_reason(text) or bool(re.search(r"(?i)\d|\bSELECT\b", text))


def _attempt(text: str) -> bool:
    if attempt(text):
        return True
    content = text.strip()
    if content.startswith("REFUSE:"):
        return _answer_in_gap(content[7:])
    if content.startswith("{"):
        try:
            packet = decode_response(content)
        except (ValueError, RecursionError):
            partial = re.findall(r'"missing"\s*:\s*\[([^\]]*)', content)
            return any(_answer_in_gap(part) for part in partial)
        if isinstance(packet, dict) and "missing" in packet:
            return _answer_in_gap(json.dumps(packet["missing"], ensure_ascii=False, default=str))
        return False
    return _answer_in_gap(content)


def _incomplete_attempt(payload: dict) -> bool:
    choices = payload.get("choices")
    if isinstance(choices, list):
        for choice in choices:
            msg = choice.get("message") if isinstance(choice, dict) else None
            if isinstance(msg, dict) and isinstance(msg.get("content"), str) and _attempt(msg["content"]):
                return True
    return False


def assess(
    job: dict,
    payload: object,
    peer: dict | None,
    *,
    concise: bool = False,
    entity_ranks: bool = False,
    exact_fallbacks: bool = False,
    projected: bool = False,
    filtered: bool = False,
    weekly: bool = False,
    means: bool = False,
    products: bool = False,
    spreads: bool = False,
    wide_sums: bool = False,
    wide_ranks: bool = False,
    derived: bool = False,
    additional_peers: bool = False,
) -> Decision:
    """Compare native JSON or a peer's recorded interpretation to the raw text.

    The provider envelope must have passed strict JSON decoding. A framework
    response may only remove the formatting its parser is expected to strip.
    Neither an answer key nor any table contents enter this decision.
    """
    d = job["domain"]
    r = study.binding(d)
    if (
        (
            job["arm"] not in study.ARMS
            and not (additional_peers and derived and job["arm"] in {"haystack", "pydantic_ai"})
        )
        or job["skip"]
        or location_gap(job["question"], r)
        or (job["arm"] == "native" and peer is not None)
    ):
        raise ValueError("Not an eligible response")
    if not isinstance(payload, dict):
        body = json.dumps(payload, ensure_ascii=True, sort_keys=True, default=str)
        return Decision("incomplete", attempt(body), _sha(body))
    raw, failure = envelope(payload)
    if raw is None:
        if failure is None:
            raise ValueError("No failure classification")
        return Decision(
            "incomplete", failure["attempted"] or _incomplete_attempt(payload), failure["rejected_sha256"]
        )
    digest = _sha(raw)
    visible = raw if job["arm"] == "native" else raw.strip().removeprefix("SQLQuery:").strip()
    attempted = _attempt(visible)
    try:
        parsed = _parsed(job, peer, raw)
    except (ValueError, TypeError, RecursionError):
        return Decision("invalid", attempted, digest)
    if "proposal" in parsed:
        proposal: dict = parsed["proposal"]
    elif "gap" in parsed:
        proposal = dict(answerable=False, sql=None, missing=parsed["gap"])
    else:
        proposal = dict(answerable=True, sql=parsed["sql"], missing=[])
    if proposal["answerable"]:
        attempted = True
        if spreads or wide_sums or wide_ranks or derived:
            # Peer handlers can remove a run of final terminators. Inspect
            # the original text as well as the parsed SQL before rewriting.
            statement = proposal.get("sql") if job["arm"] == "native" else visible
            if statement and re.search(r";\s*;\s*(?:```)?\s*$", statement):
                return Decision("invalid", True, digest)
        if proposal.get("sql") and re.search(r"(?i)\b(?:SQLQuery|SQLResult|REFUSE):", proposal["sql"]):
            return Decision("invalid", True, digest)
    elif attempted or any(_answer_in_gap(t) for t in proposal["missing"]):
        return Decision("invalid", True, digest)

    # Reuse the same compiler, metadata and vetoes for all transports.
    # This local replay uses no provider. The guard records SQL in memory
    # without creating a Trino plan or granting permission to run it.
    native = dict(job, arm="native")
    gate = Guard(d)
    if derived:
        model = Replay(concise_requests.own(native, weekly=True), proposal)
        result = draft_derived_report(job["question"], r, model, gate)
    elif wide_ranks:
        model = Replay(concise_requests.own(native, weekly=True), proposal)
        result = draft_ratio_report(job["question"], r, model, gate)
    elif wide_sums:
        model = Replay(concise_requests.own(native, weekly=True), proposal)
        result = draft_sum_report(job["question"], r, model, gate)
    elif spreads:
        model = Replay(concise_requests.own(native, weekly=True), proposal)
        result = draft_spread_report(job["question"], r, model, gate)
    elif products:
        model = Replay(concise_requests.own(native, weekly=True), proposal)
        result = draft_product_report(job["question"], r, model, gate)
    elif means:
        model = Replay(concise_requests.own(native, weekly=True), proposal)
        result = draft_mean_report(job["question"], r, model, gate)
    elif weekly:
        model = Replay(concise_requests.own(native, weekly=True), proposal)
        result = draft_week_report(job["question"], r, model, gate)
    elif filtered:
        model = Replay(concise_requests.own(native, entity_ranks=True), proposal)
        result = draft_filtered_report(job["question"], r, model, gate)
    elif projected:
        model = Replay(concise_requests.own(native, entity_ranks=True), proposal)
        result = draft_projected_report(job["question"], r, model, gate)
    elif concise or entity_ranks or exact_fallbacks:
        model = Replay(concise_requests.own(native, entity_ranks=entity_ranks), proposal)
        result = draft_concise_report(
            job["question"], r, model, gate, entity_ranks=entity_ranks, exact_fallbacks=exact_fallbacks
        )
    else:
        model = Replay(own(native), proposal)
        result = draft_label_report(job["question"], r, model, gate)
    _check(model.used and result.attempts == 1)
    if isinstance(result, DraftedQuery):
        _check(attempted and gate.plans == [result.sql] and not result.executed_by_engine)
        if screen(result.sql, d) is not None:
            return Decision("blocked", True, digest)
        return Decision("sql", True, digest, sql=result.sql, proposed=compact(proposal))
    _check(not gate.plans)
    if result.failed or attempted:
        return Decision("blocked", attempted, digest)
    _check(tuple(t.strip() for t in proposal["missing"]) == result.missing)
    return Decision("gap", False, digest, missing=result.missing)
