"""Build and validate five local request streams using only authorized release facts.

The registration caller verifies the old question banks and supplies their texts
for duplicate detection. No historical text or answer label enters a request.
"""

from __future__ import annotations

import sys
from collections.abc import Iterator, Set
from pathlib import Path

from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.related_planner import glossary
from ontaix_engine.analytics.scoped_draft import Release
from trial.answer_prompts import SQL, TASK
from trial.candidate_preflight import Probe
from trial.end_to_end import require
from trial.framework_compare import ADDITIONAL, ARMS, SYSTEM, exchange
from trial.portable_admission import context, eligible
from trial.portable_fixtures import DOMAINS, binding
from trial.portable_path import request as native_request
from trial.suggestion_catalog import compact

_KEYS = ("domain", "index", "question")
_FIRST = len(DOMAINS) * 5 * len(ARMS)
_TOTAL = _FIRST + len(DOMAINS) * len(ARMS)


def _normalize(text: str) -> str:
    require(type(text) is str and text.strip())
    return " ".join(text.casefold().split())


def _release(item: dict) -> Release:
    question = item["question"]
    require(
        type(question) is str
        and 0 < len(question) <= 1500
        and question.strip() == question
        and "\x00" not in question
    )
    question.encode("utf-8")
    release = binding(item["domain"])
    require(eligible(question, release))
    return release


def _ordered(bank: list[dict]) -> list[dict]:
    require(type(bank) is list and len(bank) == len(DOMAINS) * 5)
    require(
        all(
            type(q) is dict and set(q) == set(_KEYS) and type(q["domain"]) is int and type(q["index"]) is int
            for q in bank
        )
    )
    require(sorted((q["domain"], q["index"]) for q in bank) == [(d, i) for d in DOMAINS for i in range(5)])
    require(len({_normalize(q["question"]) for q in bank}) == len(bank))
    jobs = []
    for repeat in (False, True):
        for item in bank:
            if repeat and item["index"] != 2:
                continue
            _release(item)
            start = len(jobs) // len(ARMS) % len(ARMS)
            for arm in ARMS[start:] + ARMS[:start]:
                key = f"full-{item['domain']}-{item['index']}"
                jobs.append(dict(item, arm=arm, id=key, skip=None, repeat=repeat, effort="low"))
    require(len(jobs) == _TOTAL)
    return jobs


def schedule(bank: list[dict], previous: Set[str]) -> list[dict]:
    """Validate all 15 new items against a verified history, then preserve author order."""
    require(isinstance(previous, Set) and previous)
    jobs = _ordered(bank)
    known = {_normalize(text) for text in previous}
    require(all(_normalize(q["question"]) not in known for q in bank))
    return jobs


def _terms(release: Release) -> str:
    return glossary(release) if isinstance(release, RelatedRelease) else release.glossary()


def peer(job: dict, *, weekly: bool = False) -> dict:
    """Return a fresh packet. The two additional framework adapters consume its arm key."""
    require(job["arm"] in ARMS and job["arm"] != "native" and job["skip"] is None)
    release = _release(job)
    text = "\n".join((_terms(release), TASK, "Question: " + job["question"], SQL))
    return dict(arm=job["arm"], context=context(release), question=text)


def validate(job: dict, request: dict, *, weekly: bool = False) -> None:
    """Check the rendered messages before dispatch and again when parsing a reply."""
    require(job["arm"] in ARMS and job["skip"] is None)
    require(type(request) is dict and set(request) == {"messages"} and len(compact(request).encode()) <= 8500)
    release = _release(job)
    if job["arm"] == "native":
        require(request == native_request(job["question"], release))
        return
    require(type(request["messages"]) is list)
    messages: list[dict] = request["messages"]
    require(
        all(type(m) is dict and set(m) == {"role", "content"} and type(m["content"]) is str for m in messages)
    )
    packet = peer(job)
    if job["arm"] in ADDITIONAL:
        user = "Schema\n" + packet["context"] + "\n\nRequest\n" + packet["question"]
        require(messages == [dict(role="system", content=SYSTEM), dict(role="user", content=user)])
    else:
        require(len(messages) == 1 and messages[0]["role"] == "user")
    rendered = messages[-1]["content"]
    for part in (packet["context"], packet["question"], _terms(release), TASK, SQL):
        require(rendered.count(part) == 1)
    # A short question may itself be a catalog label. Check for extra copies
    # outside the exact catalog and task blocks supplied to the framework.
    remainder = rendered.replace(packet["context"], "").replace(packet["question"], "")
    require(job["question"] not in remainder)


def batch(
    arm: str, jobs: list[dict], raw: list[str], interpreters: dict[str, Path]
) -> Iterator[tuple[dict, dict | None]]:
    """Render native requests locally and delegate peer formatting and parsing to each handler."""
    require(arm in ARMS and len(jobs) == len(raw))
    require(all(j["arm"] == arm and j["skip"] is None for j in jobs))
    require(all(isinstance(text, str) for text in raw))
    if arm == "native":
        for j in jobs:
            yield native_request(j["question"], _release(j)), None
        return
    probes = [Probe("full", j, text, "unused") for j, text in zip(jobs, raw, strict=True)]
    yield from exchange(arm, probes, interpreters, profile=sys.modules[__name__])


def templates(
    jobs: list[dict], interpreters: dict[str, Path], *, previous: Set[str] | None = None
) -> list[dict]:
    """Reconstruct the schedule before rendering and require identical repeated messages."""
    require(len(jobs) == _TOTAL and all(type(j) is dict and set(_KEYS) <= set(j) for j in jobs))
    bank = [{k: j[k] for k in _KEYS} for j in jobs[: _FIRST : len(ARMS)]]
    expected = _ordered(bank) if previous is None else schedule(bank, previous)
    require(compact(jobs) == compact(expected))
    requests = {}
    for arm in ARMS:
        part = [j for j in jobs if j["arm"] == arm]
        replies = ["REFUSE: unavailable"] * len(part)
        pairs = batch(arm, part, replies, interpreters)
        for j, (body, _) in zip(part, pairs, strict=True):
            validate(j, body)
            require(requests.setdefault((arm, j["id"]), body) == body)
    return [requests[j["arm"], j["id"]] for j in jobs]
