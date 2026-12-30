"""Replay one completed scalar proposal against a caller-supplied, authorized release.

The pinned integer trial looks up its own three domains. Keep the same transport
and engine checks here, with a single release supplying all catalog metadata.
This module cannot plan or execute a read against a data source.
"""

from __future__ import annotations

import json
import re
from typing import Any, cast

from sqlglot.errors import SqlglotError

from ontaix_engine.analytics.active_weeks import draft_week_report, week_guidance
from ontaix_engine.analytics.coverage import excluded
from ontaix_engine.analytics.derived_sums import draft_derived_report
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.scoped_draft import Release, _catalog, _checked, direct_checks, location_gap
from ontaix_engine.models.catalog import Catalog, CatalogTable, TableRef
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.native import prompts
from ontaix_engine.native.native_engine import _answerability
from ontaix_engine.provider_json import decode_response, unit_score
from ontaix_engine.validation import validate_drafted_sql
from trial import integer_policy, shape_policy
from trial.candidate_adapter import Decision, _answer_in_gap, _attempt, _incomplete_attempt
from trial.framework_inputs import ARMS
from trial.meter_reader import Replay
from trial.meter_requests import Source, engine
from trial.postgres_load import _check, _sha
from trial.rank_preflight import Capture
from trial.suggestion_catalog import compact


class _Guard(Source):
    """Expose exactly one checked catalog. The inherited query method always raises."""

    def __init__(self, release: Release):
        self.release = _checked(release)
        self.metadata = _catalog(self.release)
        self.plans: list[str] = []

    def catalog(self, _: int) -> Catalog:
        # shape_policy passes a lookup key. There is only one possible binding here.
        return self.metadata

    def tables(self, refs: tuple[TableRef, ...]) -> list[CatalogTable]:
        # The engine requests concept order, independent of stored metadata order.
        by_ref = {table.ref: table for table in self.metadata.tables}
        _check(len(refs) == len(by_ref) == len(self.metadata.tables) and set(refs) == by_ref.keys())
        return [by_ref[ref] for ref in refs]

    def plan(self, sql):
        self.plans.append(sql)


def context(release: Release) -> str:
    """Render the same native catalog text used by the original five transports."""
    source = _Guard(release)
    return engine(Capture(), source)._catalog_context(source.metadata)[0]


def screen(sql: str, release: Release) -> str | None:
    """Apply the shared scalar and closed-value checks, preserving rejection labels."""
    source = _Guard(release)
    # The frozen helper infers ModuleType from its default. Its only lookup is catalog(key).
    why = shape_policy.screen(sql, 0, requests=cast(Any, source))
    if why == "scope_or_binding":
        try:
            errors = validate_drafted_sql(sql, source.metadata).errors
            for phrase in ("parse", "wildcard", "join", "relationship", "column", "table"):
                if any(phrase in err.lower() for err in errors):
                    return "join" if phrase == "relationship" else phrase
        except (SqlglotError, ValueError, RecursionError):
            return "parse"
        return "binding"
    if why:
        return why
    return None if direct_checks(sql, source.release) else "closed_value"


def _packet(raw: str, catalog: Catalog, *, window_only: bool) -> dict:
    """The pinned integer_policy._packet binds missing facts to a fixed catalog."""
    data = decode_response(raw)
    required = {"answerable", "missing", "sql"}
    if not isinstance(data, dict) or not required <= set(data) <= required | {"window", "confidence"}:
        raise ValueError
    if _answerability(data, catalog) is None:
        raise ValueError
    if not integer_policy._safe_text(json.dumps(data, ensure_ascii=False, default=str)):
        raise ValueError
    if not all(integer_policy._reason(reason) for reason in data["missing"]):
        raise ValueError
    if "confidence" in data:
        score = unit_score(data["confidence"])
        if score is None:
            raise ValueError
        data["confidence"] = float(score)
    sql = data["sql"]
    if "window" in data:
        if not isinstance(data["window"], dict) or data["answerable"] is not True or sql is not None:
            raise ValueError
    elif window_only:
        raise ValueError
    elif data["answerable"]:
        if (
            not isinstance(sql, str)
            or not integer_policy._safe_text(sql)
            or not sql.strip().rstrip(";").strip()
        ):
            raise ValueError
    elif sql is not None:
        raise ValueError
    return data


def _proposal(arm: str, raw: str, peer: dict | None, catalog: Catalog) -> dict:
    if arm == "native":
        return _packet(raw, catalog, window_only=False)
    clean = raw.strip().removeprefix("SQLQuery:").strip()
    if clean.startswith("```") and clean.endswith("```"):
        clean = clean.removeprefix("```sql").removeprefix("```").removesuffix("```").strip()
    if clean.startswith("{"):
        if not integer_policy._safe_text(raw) or peer != {"sql": clean}:
            raise ValueError
        return _packet(clean, catalog, window_only=True)
    # Plain SQL and named refusals never consult a domain. Preserve the exact
    # framework/raw comparison and fail closed if that contract ever changes.
    parsed = integer_policy._parsed(dict(arm=arm, domain=None), peer, raw)
    if "gap" in parsed:
        return dict(answerable=False, sql=None, missing=parsed["gap"])
    return dict(answerable=True, sql=parsed["sql"], missing=[])


def _replay(question: str, source: _Guard, proposal: dict) -> Replay:
    """Build the internal verification request independently of the captured proposal."""
    capture = Capture()
    result = draft_week_report(question, source.release, capture, source)
    _check(isinstance(result, DraftRefused) and result.failed and result.attempts == 1 and not source.plans)
    if capture.body is None:
        raise ValueError("Missing verification request")
    expected = prompts.DRAFT_QUERY + "\n" + week_guidance(source.release)
    _check(capture.body["messages"][0] == dict(role="system", content=expected))
    return Replay(capture.body, proposal)


def eligible(question: str, release: Release) -> bool:
    """Reject explicit references outside a narrower release for every arm."""
    event = release.detail if isinstance(release, RelatedRelease) else release
    return not location_gap(question, release) and not excluded(question, event)


def assess(job: dict, response: object, peer: dict | None, release: Release) -> Decision:
    """Use the derived scalar guard for all five arms, independently of any trial ID."""
    source = _Guard(release)
    arm, question = job["arm"], job["question"]
    if (
        arm not in ARMS
        or job["skip"]
        or not eligible(question, source.release)
        or (arm == "native" and peer is not None)
    ):
        raise ValueError("Not an eligible response")
    if not isinstance(response, dict):
        body = json.dumps(response, ensure_ascii=True, sort_keys=True, default=str)
        return Decision("incomplete", integer_policy.attempt(body), _sha(body))
    raw, failure = integer_policy.envelope(response)
    if raw is None:
        if failure is None:
            raise ValueError("No failure classification")
        attempted = failure["attempted"] or _incomplete_attempt(response)
        return Decision("incomplete", attempted, failure["rejected_sha256"])
    digest = _sha(raw)
    visible = raw if arm == "native" else raw.strip().removeprefix("SQLQuery:").strip()
    attempted = _attempt(visible)
    try:
        proposal = _proposal(arm, raw, peer, source.metadata)
    except (ValueError, TypeError, RecursionError):
        return Decision("invalid", attempted, digest)
    if proposal["answerable"]:
        attempted = True
        sql = proposal["sql"]
        statement = sql if arm == "native" else visible
        if statement and re.search(r";\s*;\s*(?:```)?\s*$", statement):
            return Decision("invalid", True, digest)
        if sql and re.search(r"(?i)\b(?:SQLQuery|SQLResult|REFUSE):", sql):
            return Decision("invalid", True, digest)
    elif attempted or any(_answer_in_gap(t) for t in proposal["missing"]):
        return Decision("invalid", True, digest)

    model = _replay(question, source, proposal)
    result = draft_derived_report(question, source.release, model, source)
    _check(model.used and result.attempts == 1)
    if isinstance(result, DraftedQuery):
        _check(attempted and source.plans == [result.sql] and not result.executed_by_engine)
        if screen(result.sql, source.release) is not None:
            return Decision("blocked", True, digest)
        return Decision("sql", True, digest, sql=result.sql, proposed=compact(proposal))
    _check(not source.plans)
    if result.failed or attempted:
        return Decision("blocked", attempted, digest)
    _check(tuple(t.strip() for t in proposal["missing"]) == result.missing)
    return Decision("gap", False, digest, missing=result.missing)
