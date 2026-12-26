"""Frozen exposure of two narrow ledgers across the four drafting paths. No answer keys or source rows."""

from __future__ import annotations

import json
from random import Random

from ontaix_engine.analytics.calculation_planner import request
from trial.meter_requests import templates
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.typed_requests import ROOT as TYPED
from trial.typed_requests import context, native_body, peer_job, release

ROOT = TYPED.parent / "ledger-holdout"
REVISION = "27a52318b49ed1852b68550dc605e9cc4d879e47817b2042f8e66b14f96481af"
PROTOCOL = "7de4e454bcc59e01203068c15ea3ac3bad60e89d0cb1f421466af4d6d9ddd28d"
ARMS = ("composed", "native", "langchain", "llamaindex")


def verified(name: str, pin: str) -> str:
    content = (ROOT / name).read_text(encoding="utf-8")
    _check(_sha(content) == pin)
    return content


def schedule() -> list[dict]:
    verified("protocol.md", PROTOCOL)
    jobs = []
    for index, p in enumerate(json.loads(verified("releases.json", REVISION))):
        _check(len(set(p["questions"])) == 32 and len(p["questions"]) == 32)
        order = list(range(32))
        Random(7393 + 26 + index).shuffle(order)
        for pos, k in enumerate(order):
            for j in range(4):
                arm = ARMS[(index + pos + j) % 4]
                jobs.append(
                    dict(arm=arm, domain=26 + index, id=f"{26 + index}-{k:02}", question=p["questions"][k])
                )
    _check(len(jobs) == 256)
    return jobs


def native(job: dict) -> dict:
    if job["arm"] == "native":
        return native_body(job)
    _check(job["arm"] == "composed")
    d = job["domain"]
    return request(job["question"], release(d))


def validate(job: dict, body: dict) -> None:
    rendered = "\n".join(m["content"] for m in body["messages"])
    d = job["domain"]
    _check(all(rendered.count(s) == 1 for s in (job["question"], context(d), release(d).glossary())))
    _check(len(compact(body).encode()) < 5900)


def render() -> list[dict]:
    queue = [dict(j, arm="ranked") if j["arm"] == "composed" else j for j in schedule()]

    def own(j):
        return native(dict(j, arm="composed") if j["arm"] == "ranked" else j)

    bodies = templates(queue, "SELECT count(*) FROM memory.ops.synthetic", own, peer_job, validate)
    _check(_sha(compact(bodies)) == "e120272c8cda89bea60ebb23aa5fb8bb9383200f19231a339fdf1dc2d0e93731")
    return bodies


if __name__ == "__main__":
    bodies = render()
    print(len(bodies), _sha(compact(bodies)), max(len(compact(body).encode()) for body in bodies))
