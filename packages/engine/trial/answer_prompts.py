"""Short scalar request for each installed handler. No examples, reference answers or data rows."""

from __future__ import annotations

import re

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.related_planner import glossary
from trial import integer_requests as study
from trial.integer_policy import envelope
from trial.postgres_load import _check
from trial.suggestion_catalog import compact

TASK = (
    "Use only the authorized catalog and three-part table names exactly as given. "
    "Write one read-only Trino SELECT returning ONE integer cell. No explanations or Markdown. "
    "Use an outer COUNT, COUNT_IF or SUM. Empty sums are zero: use COALESCE(SUM(...),0). "
    "Filter on the exact stored codes. Respect the requested grain. "
    "Do not replace a missing fact with a proxy. Never invent tables, columns or results."
)
SQL = "Output SQL only. If impossible, output REFUSE: followed only by the missing field name."
NATIVE = (
    'Return exactly one JSON object. If possible: {"answerable":true,"sql":"SELECT ...","missing":[]}. '
    'If impossible: {"answerable":false,"sql":null,"missing":["missing field name"]}.'
)


def terms(d: int) -> str:
    r = study.binding(d)
    return glossary(r) if isinstance(r, RelatedRelease) else r.glossary()


def common(job: dict) -> str:
    d = job["domain"]
    return terms(d) + "\n" + TASK + "\nQuestion: " + job["question"]


def own(job: dict, *, weekly: bool = False) -> dict:
    _check(job["arm"] == "native")
    return dict(
        messages=[
            dict(role="system", content="You draft one authorized Trino query. " + NATIVE),
            dict(
                role="user",
                content=study.context(job["domain"]) + "\n" + common(job) + "\n" + NATIVE.split(".")[0] + ".",
            ),
        ]
    )


def peer(job: dict, *, weekly: bool = False) -> dict:
    _check(job["arm"] != "native")
    return dict(arm=job["arm"], context=study.context(job["domain"]), question=common(job) + "\n" + SQL)


def validate(job: dict, request: dict, *, weekly: bool = False):
    text = "\n".join(m["content"] for m in request["messages"])
    _check(set(request) == {"messages"} and len(compact(request).encode()) <= 8500)
    _check(text.count(common(job)) == 1 and text.count(study.context(job["domain"])) == 1)
    if job["arm"] == "native":
        _check(request == own(job))
    else:
        _check(text.count(peer(job)["question"]) == 1)


def transport(reply: dict, arm: str) -> dict:
    """Preserve the provider envelope. Only a single matching outer fence is optional."""
    raw, _ = envelope(reply)
    if raw is None or raw.count("```") != 2:
        return reply
    tag = "json" if arm == "native" else "sql"
    matched = re.fullmatch(r"\s*```(?:" + tag + r")?[ \t]*\r?\n(.+?)\r?\n```\s*", raw, re.I | re.S)
    if matched is None:
        return reply
    choice = reply["choices"][0]
    message = dict(choice["message"], content=matched[1])
    return dict(reply, choices=[dict(choice, message=message)])
