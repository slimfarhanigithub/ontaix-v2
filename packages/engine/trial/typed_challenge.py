"""Separate, paired stress study of unsupported predicates and distinct counts."""

from __future__ import annotations

import json
from random import Random

from ontaix_engine.analytics.planner import request
from trial.postgres_load import _check, _sha
from trial.typed_requests import context, release, validate, verified

EXTRA = "3d5046b9186db9a205887e3cb69f0f5e11b022d5c8430a60c41ea9cb253c45f9"
PROTOCOL = "6a10bb9a5f8afa0247ed8adc6d0f9dda54f5b34c9659e2124e66d77d6c63f8cf"
PROMPTS = "e09b9e4bb9f60de704a9cb72cba7e2a879a6e6689db4de4557c967f77e933b97"


def schedule() -> list[dict]:
    items = json.loads(verified("extra-releases.json", EXTRA))
    jobs = []
    for d, p in enumerate(items, 20):
        _check(len(p["questions"]) == 40)
        positions = list(range(40))
        Random(4569 + d).shuffle(positions)
        for i, k in enumerate(positions):
            order = ("typed", "guided") if (d + i) % 2 == 0 else ("guided", "typed")
            for arm in order:
                jobs.append(dict(arm=arm, domain=d, id=f"{d:02}-{k:02}", question=p["questions"][k]))
    _check(len(jobs) == 320)
    return jobs


def native_body(job: dict) -> dict:
    d = job["domain"]
    body = request(job["question"], context(d), release(d))
    if job["arm"] == "guided":
        protocol = verified("extra-protocol.md", PROTOCOL)
        hint = "\n".join(line[2:] for line in protocol.splitlines() if line.startswith("> "))
        _check(len(hint) > 600)
        body["messages"][0]["content"] += "\n" + hint
    validate(job, body)
    return body


def render() -> list[dict]:
    bodies = [native_body(job) for job in schedule()]
    from trial.suggestion_catalog import compact

    _check(_sha(compact(bodies)) == PROMPTS)
    return bodies
