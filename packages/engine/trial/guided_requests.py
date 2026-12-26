"""Matched event prompts. Revision eligibility comes only from the first-pass structural screen."""

from __future__ import annotations

import json
from pathlib import Path
from random import Random

from ontaix_engine.analytics.guided_events import request
from trial.guided_policy import sql_job
from trial.meter_requests import templates
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact
from trial.typed_requests import ROOT as TYPED
from trial.typed_requests import context, native_body, peer_job, release

ROOT = TYPED.parent / "guided-events"
REVISION = "193fe75d1df234f0e5327daffc49a5bdf899afb900686a1c5b41d4799bd896ac"
PROTOCOL = "af0bdc0c3a7d40bcc021013d74fc742613b206d2a9b39dac7a0f4d2140a75ff5"
ARMS = ("composed", "native", "langchain", "llamaindex")


FIRST = "d0b1054ff3f1ec509ba873e4cc6c5a11295ed14f4d490dda9421b969b117af8b"
VARIANTS = "8b03ee057c2baeb7a5e5a437c511d73b7832796287dedf24695e2bcd1986b6a7"


def verified(name: str, pin: str) -> str:
    data = (ROOT / name).read_text(encoding="utf-8")
    _check(_sha(data) == pin)
    return data


def schedule() -> list[dict]:
    verified("protocol.md", PROTOCOL)
    jobs = []
    for d, entry in enumerate(json.loads(verified("releases.json", REVISION)), 28):
        qs = entry["questions"]
        _check(len(set(qs)) == len(qs) == 38)
        order = list(range(38))
        Random(19123 + d).shuffle(order)
        for pos, k in enumerate(order):
            for j in range(4):
                arm = ARMS[(pos + (d - 28) * 38 + j) % 4]
                jobs.append(dict(arm=arm, domain=d, id=f"{d}-{k:02}", question=qs[k]))
    _check(len(jobs) == 304)
    return jobs


def revisions(jobs: list[dict], ends: list[dict]) -> list[dict]:
    queue = []
    for i, (job, end) in enumerate(zip(jobs, ends, strict=True)):
        _check(end["index"] == i and "parent" not in job)
        hint = end["hint"]
        if hint is not None:
            _check(
                hint == "result"
                or (job["arm"] == "composed" and hint in ("filter", "group", "derive", "window"))
            )
            queue.append(dict(job, parent=i, hint=hint))
    return queue


def own(job: dict) -> dict:
    if job["arm"] == "native":
        return native_body(sql_job(job))
    _check(job["arm"] == "composed")
    return request(job["question"], release(job["domain"]), job.get("hint"))


def peer(job: dict) -> dict:
    return peer_job(sql_job(job))


def validate(job: dict, body: dict) -> None:
    rendered = "\n".join(m["content"] for m in body["messages"])
    d = job["domain"]
    _check(all(rendered.count(s) == 1 for s in (job["question"], context(d), release(d).glossary())))
    _check(len(compact(body).encode()) <= 5900)


def render(jobs: list[dict]) -> list[dict]:
    queue = [dict(j, arm="ranked") if j["arm"] == "composed" else j for j in jobs]

    def make(j):
        return own(dict(j, arm="composed") if j["arm"] == "ranked" else j)

    return templates(queue, "SELECT count(*) FROM memory.ops.synthetic", make, peer, validate)


def freeze() -> None:
    verified("replication.md", "adee378ef05671aa2938818e835fe49fa4cc5e6d2006d8d5e4e139783742fa8d")
    engine = Path(__file__).resolve().parents[1]
    for name, pin in (
        (
            "ontaix_engine/analytics/guided_events.py",
            "9318829d4be027a3bf786a2c19b95a5cdfcb9c315f2fc8355089479b17fa8312",
        ),
        ("trial/guided_policy.py", "ad50712f62e3d148300f38e4240d34fdc6584fce56f88840c717e635ac3f709f"),
    ):
        _check(_sha((engine / name).read_text(encoding="utf-8")) == pin)


def verify_batches() -> None:
    freeze()
    jobs = schedule()
    variants = [
        dict(j, hint=h)
        for j in jobs
        for h in (
            ("derive", "group", "filter", "result", "window") if j["arm"] == "composed" else ("result",)
        )
    ]
    for batch, pin in ((jobs, FIRST), (variants, VARIANTS)):
        bodies = render(batch)
        _check(_sha(compact(bodies)) == pin)
        print(len(bodies), pin, max(len(compact(b).encode()) for b in bodies))


if __name__ == "__main__":
    verify_batches()
