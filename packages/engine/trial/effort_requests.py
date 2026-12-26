"""Fixed requests for paired model effort on independent synthetic questions."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from random import Random

from ontaix_engine.analytics import program_planner, related_planner, review_planner
from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.models.catalog import Catalog
from trial import shape_requests, typed_requests
from trial.guided_policy import sql_job
from trial.guided_requests import ARMS
from trial.meter_order import COMMON, FORMAT
from trial.meter_requests import Capture, Source, engine, templates
from trial.postgres_load import _check, _sha
from trial.related_data import bind
from trial.suggestion_catalog import compact

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/effort-pilot"
DOMAINS = (32, 33)
EFFORT = ("none", "low")
PROTOCOL = "c4e99a3bb52043c409043720a753dfa0b81288f40831374128f3f8fa9563e706"
SPEC = "00cd60df6e13d3e8d1733eb42e22df76bd1d060aa41dba092c1865054a27e61a"
BANK = "d9cfd4bc431df3cb06ca062233d64417e398b9291d0441cc33731d82af3d9ec5"
FIRST = "23e20b2720c5ba0975d4e0f67a177f005420aa818f84d7ee879711bc03126263"
VARIANTS = "4cc7b4e2caab2361169ece7532dedb5793f1e358396bf27d347a0755fd9a5183"


def verified(name: str, pin: str) -> str:
    data = (ROOT / name).read_text(encoding="utf-8")
    _check(_sha(data) == pin)
    return data


def spec(d: int) -> dict:
    _check(d in DOMAINS)
    return json.loads(verified("schemas.json", SPEC))[d - 32]


@lru_cache
def release(d: int) -> EventRelease:
    p = spec(d)
    return EventRelease(
        table="memory.ops." + p["table"],
        scope="scoped-detail",
        revision=SPEC,
        item=p["item"],
        entity=p["entity"],
        fields=tuple(p["columns"]),
        states=tuple(map(tuple, p["states"])),
        areas=tuple(p["areas"]),
        permitted_areas=tuple(p["areas"]),
        flag=p["flag"],
        definition=p["definition"],
    )


@lru_cache
def linked() -> RelatedRelease:
    p = spec(33)
    return bind(release(33), p["parent_table"], tuple(p["parent_fields"]), tuple(p["zones"]), SPEC)


def catalog(d: int) -> Catalog:
    _check(d in DOMAINS)
    return linked().catalog if d == 33 else typed_requests.event_catalog(release(d))


class Scoped(Source):
    def __init__(self, d: int):
        self.domain = d

    def tables(self, refs):
        tables = catalog(self.domain).tables
        _check(refs == tuple(t.ref for t in tables))
        return list(tables)


@lru_cache
def context(d: int) -> str:
    value = engine(Capture(), Scoped(d))._catalog_context(catalog(d))[0]
    if d == 33:
        _check(value == related_planner.context(linked()))
    return value


def glossary(d: int) -> str:
    return related_planner.glossary(linked()) if d == 33 else release(d).glossary()


def question(job: dict) -> str:
    return sql_job(job)["question"] + " " + glossary(job["domain"]) + " " + COMMON


def own(job: dict) -> dict:
    d = job["domain"]
    _check(d in DOMAINS)
    if job["arm"] == "native":
        model = Capture()
        engine(model, Scoped(d)).draft_query(question(job), catalog(d))
        if model.body is None:
            raise ValueError("No direct request")
        return model.body
    _check(job["arm"] in ("ranked", "composed"))
    return program_planner.request(job["question"], binding(d), job.get("hint"))


def binding(d: int) -> EventRelease | RelatedRelease:
    _check(d in DOMAINS)
    return linked() if d == 33 else release(d)


def peer(job: dict) -> dict:
    return dict(arm=job["arm"], context=context(job["domain"]), question=question(job) + FORMAT)


def validate(job: dict, body: dict) -> None:
    d = job["domain"]
    content = "\n".join(m["content"] for m in body["messages"])
    _check(all(content.count(item) == 1 for item in (context(d), glossary(d), job["question"])))
    _check(len(compact(body).encode()) <= 11500)


def render(jobs: list[dict]) -> list[dict]:
    queue = [dict(j, arm="ranked") if j["arm"] == "composed" else j for j in jobs]
    return templates(queue, "SELECT count(*) FROM memory.ops.synthetic", own, peer, validate)


def schedule() -> list[dict]:
    verified("protocol.md", PROTOCOL)
    bank = json.loads(verified("questions.json", BANK))
    jobs = []
    for d, questions in zip(DOMAINS, bank, strict=True):
        _check(len(questions) == len(set(questions)) == 11)
        positions = list(range(11))
        Random(49300 + d).shuffle(positions)
        for pos, i in enumerate(positions):
            for j in range(8):
                idx = (pos + j) % 8
                jobs.append(
                    dict(
                        arm=ARMS[idx % 4],
                        effort=EFFORT[idx // 4],
                        id=f"{d}-{i:02}",
                        domain=d,
                        question=questions[i],
                    )
                )
    _check(len(jobs) == 176)
    return jobs


def hints(job: dict) -> tuple[str, ...]:
    if job["arm"] != "composed":
        return ("result",)
    base = ("structure",) if job["domain"] == 33 else ("derive", "group", "filter", "result", "window")
    return base + tuple(review_planner._HINTS)


def variants(jobs: list[dict]) -> list[dict]:
    return [dict(j, hint=h) for j in jobs for h in hints(j)]


def freeze() -> None:
    shape_requests.freeze()
    base = Path(__file__).resolve().parents[1]
    for name, pin in FROZEN.items():
        _check(_sha((base / name).read_text(encoding="utf-8")) == pin)


FROZEN = {
    "ontaix_engine/analytics/event_program.py": (
        "dff8c525052328a2e92de4db8a3d6291b997e2abede9195a772d048f3eefdd90"
    ),
    "ontaix_engine/analytics/program_planner.py": (
        "64291eda061bc7cff3ff102744e5ac0c73b3d3eb29802a54bf8eb277bdb69610"
    ),
    "ontaix_engine/analytics/coverage.py": (
        "9603bbd390192ef9342f63a5727b3b207905fdefd674e8a2b558fa76658afda2"
    ),
    "ontaix_engine/analytics/review_planner.py": (
        "e66c4b2e3d8aac7a06c0ea67e2c67a55d31771411a0bf840638243b2603fdba2"
    ),
    "trial/effort_data.py": "74df5953dae221deeb6412ca0046ade24c925f6f84c8389e7d4a3d8ce0b7e08a",
    "trial/effort_policy.py": "e44aed80ba3fe47c22fbb73a548f8bbced4f139caa5bba5f77ea75e2a8d07af8",
    "trial/shape_policy.py": "d346e0d71f011c55959eed8490a6f4d0b82cdae68e990be8383fb92bb7e93a6b",
    "trial/typed_requests.py": "e64c1c71e6879c180661498b63975f933ab3f0466cc99bfea0cd3a098b87ca04",
    "trial/effort_orchard.py": "510da7448d762c892741ffcef96c575d4dca0fe7aeb905e75de4895b1be92add",
    "trial/effort_campus.py": "743bd470fe599525b1fd86f9c9ab3777036e09ff32e37e70e716cdaf768a20a8",
    "trial/effort_truth.py": "b6b4c043ba75d4ef6debcb4b56dd0a8d7b18e4f3e152dc4c8947950f69578ab6",
    "trial/shape_rounds.py": "13730b4c071bdc3651dab7c9eefe178619d5abbe16ec9a71e7cc6eabd1b560f8",
    "trial/effort_rounds.py": "0b3b408118420832aa9681f2928c22302b1741b814923eab9ebda90517e561e2",
}


if __name__ == "__main__":
    freeze()
    jobs = schedule()
    for batch, pin in ((jobs, FIRST), (variants(jobs), VARIANTS)):
        bodies = render(batch)
        _check(_sha(compact(bodies)) == pin)
        print(len(bodies), pin, max(len(compact(body).encode()) for body in bodies))
