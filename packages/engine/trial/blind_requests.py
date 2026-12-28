"""Blind, equal-input comparison on two authorized views. No answer keys or source rows."""

from __future__ import annotations

import json
from random import Random

from ontaix_engine.analytics.planner import request
from ontaix_engine.analytics.routing import GUIDANCE
from trial.meter_requests import templates
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.typed_requests import ROOT as TYPED
from trial.typed_requests import context, native_body, peer_job, release, validate

ROOT = TYPED.parent / "blind-releases"
REVISION = "1e3487756fcf07c01ae6cb11f0015b1aeccdd735e2dbc9e75a6997cbc4f04823"
PROTOCOL = "5f1977f3d45f2b41e67825dbf41b46ea26f0d4df388d3e02b3c10a9a508d5e3e"
ARMS = ("guided", "native", "langchain", "llamaindex")


def verified(name: str, pin: str) -> str:
    content = (ROOT / name).read_text(encoding="utf-8")
    _check(_sha(content) == pin)
    return content


def schedule() -> list[dict]:
    verified("protocol.md", PROTOCOL)
    jobs = []
    for index, p in enumerate(json.loads(verified("releases.json", REVISION))):
        _check(len(set(p["questions"])) == 26 and len(p["questions"]) == 26)
        order = list(range(26))
        Random(11593 + index).shuffle(order)
        for pos, k in enumerate(order):
            for j in range(4):
                arm = ARMS[(index + pos + j) % 4]
                jobs.append(
                    dict(arm=arm, domain=24 + index, id=f"{24 + index}-{k:02}", question=p["questions"][k])
                )
    _check(len(jobs) == 208)
    return jobs


def native(job: dict) -> dict:
    if job["arm"] == "native":
        return native_body(job)
    _check(job["arm"] == "guided")
    d = job["domain"]
    body = request(job["question"], context(d), release(d))
    body["messages"][0]["content"] += "\n" + GUIDANCE
    return body


def render() -> list[dict]:
    queue = [dict(j, arm="ranked") if j["arm"] == "guided" else j for j in schedule()]

    def own(j):
        return native(dict(j, arm="guided") if j["arm"] == "ranked" else j)

    bodies = templates(queue, "SELECT count(*) FROM memory.ops.synthetic", own, peer_job, validate)
    _check(_sha(compact(bodies)) == "509368eb2fd9e56b2217bc0d60921680360975f2bf60a599c25f9a97b278a515")
    return bodies


if __name__ == "__main__":
    bodies = render()
    print(len(bodies), _sha(compact(bodies)), max(len(compact(body).encode()) for body in bodies))
