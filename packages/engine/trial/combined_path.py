"""Opt-in comparison path. Route using only the released facts and original question."""

from __future__ import annotations

import json
import re
from dataclasses import replace

from ontaix_engine.analytics import entity_measures as em
from ontaix_engine.analytics.scoped_draft import _locations, location_gap
from ontaix_engine.provider_json import decode_response
from trial import answer_prompts
from trial.candidate_adapter import Decision, _attempt, assess
from trial.framework_compare import payload
from trial.integer_policy import envelope
from trial.integer_requests import binding, context
from trial.postgres_load import _sha
from trial.suggestion_catalog import compact


def route(j: dict) -> str:
    if j["arm"] != "native" or j["skip"]:
        raise ValueError("Ineligible job")
    b = binding(j["domain"])
    text = " ".join(j["question"].casefold().split())
    if em._identity(text, b):
        return "identity"
    if location_gap(j["question"], b) or any(
        em._mentions(text, v) for _, values in _locations(b) for v in values
    ):
        return "general"
    if any(em._evidence(text, b, p) for p, _ in em.options(b).values()):
        return "typed"
    return "general"


def own(j: dict) -> dict:
    q = j["question"]
    d = j["domain"]
    path = route(j)
    if path == "typed":
        ops = {k: desc for k, (_, desc) in em.options(binding(d)).items()}
        data = json.dumps(dict(operations=ops, question=q), ensure_ascii=False)
        return dict(
            messages=[
                dict(role="system", content=em.SYSTEM),
                dict(role="user", content=context(d) + "\n" + answer_prompts.terms(d) + "\n" + data),
            ]
        )
    body = answer_prompts.own(j)
    rule = (
        " A distinct count needs a key for the requested subject. A note or another ID cannot replace it. "
        "For a refusal, give only the shortest missing noun phrase, without numbers or explanations."
    )
    if path == "identity":
        rule += " The requested identity has no exact released key. Name the missing identifier and decline."
    else:
        rule += (
            " Do not add positive-only filters. Count unique keys for distinct entities. "
            "For a comparison of group totals, compute one total per group in an inner SELECT. "
            "For absent details use a LEFT JOIN from parents and check the detail key for NULL."
        )
    body["messages"][0]["content"] += rule
    return body


def validate(j, body):
    if body != own(j) or len(compact(body).encode()) > 8500:
        raise ValueError("Mismatched or oversized native request")


def assess_native(j: dict, response: dict) -> Decision:
    path = route(j)
    raw, _ = envelope(response)
    if path != "typed" or raw is None:
        decision = assess(j, response, None, derived=True, additional_peers=True)
        if path == "identity" and decision.kind == "sql":
            return Decision("blocked", True, decision.digest)
        return decision

    digest = _sha(raw)
    q = j["question"]
    b = binding(j["domain"])
    requested = own(j)["messages"]

    class Completed:
        def complete_json(self, system, user):
            expected = context(j["domain"]) + "\n" + answer_prompts.terms(j["domain"]) + "\n" + user
            if system != requested[0]["content"] or expected != requested[1]["content"]:
                raise RuntimeError("Question or release changed")
            return decode_response(raw)

    try:
        choice = em.propose(q, b, Completed())
        if not isinstance(choice, em.Suggestion):
            return Decision(
                "blocked", _attempt(raw) or bool(re.search(r'"choice"\s*:\s*"(?!skip")', raw)), digest
            )
        sql = em.compile_suggestion(choice, q, b)
    except (ValueError, TypeError, RecursionError):
        return Decision("invalid", _attempt(raw), digest)
    # Pass the compiler output through the common scalar guard, preserving the original model digest.
    compiled = compact(dict(answerable=True, sql=sql, missing=[]))
    checked = assess(j, payload(compiled), None, derived=True, additional_peers=True)
    if checked.kind != "sql" or checked.sql != sql:
        return Decision("blocked", True, digest)
    return replace(checked, digest=digest)


def preflight(jobs):
    from trial.integer_requests import ROOT

    previous = json.loads((ROOT.parent / "end-to-end-five/questions.json").read_text(encoding="utf-8"))

    def normalize(row):
        return " ".join(row["question"].casefold().split())

    if set(map(normalize, jobs)) & set(map(normalize, previous)):
        raise ValueError("Repeated question from previous study")


def verify(j, record):
    path = route(j)
    if record["route"] != path or (path == "identity" and record["kind"] == "sql"):
        raise ValueError("Inconsistent route")
    if path == "typed" and record["kind"] == "sql":
        replayed = assess_native(j, payload(compact({"choice": record["choice"]})))
        if replayed.kind != "sql" or replayed.sql != record["sql"]:
            raise ValueError("Inconsistent typed result")
    elif "choice" in record:
        raise ValueError("Unexpected typed operation")
