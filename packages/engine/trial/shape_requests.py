"""Fixed requests for the independent single-view and relationship comparison."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from random import Random

from ontaix_engine.analytics import ordered_events, related_planner
from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.models.catalog import Catalog
from trial import typed_requests
from trial.guided_policy import sql_job
from trial.guided_requests import ARMS
from trial.meter_order import COMMON, FORMAT
from trial.meter_requests import Capture, Source, engine, templates
from trial.postgres_load import _check, _sha
from trial.related_data import bind
from trial.suggestion_catalog import compact

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/dual-shape"
DOMAINS = (30, 31)
PROTOCOL = "46dcee2a168c69f6a5d6847bfad75afa733a65526924a41836aaa0116d0e850b"
SPEC = "d4bb4d9bef3278fa57642e31995574f364f840b0c10cf8481eb57bdbdf4a6769"
BANK = "1ee4c0414c34ef6805c05ad60245a6e01ad708f34e09eb84bf304c4d7e69c7dd"
FIRST = "08f4642be7dfeed415ef622e3eb3291b5c56ca9c01ab2b8cb027983638815c44"
VARIANTS = "8fc7aa801dd3af732805f4036df98918aaaa3ec643a71c477e44d5e81cef310f"


def verified(name: str, pin: str) -> str:
    data = (ROOT / name).read_text(encoding="utf-8")
    _check(_sha(data) == pin)
    return data


def spec(d: int) -> dict:
    _check(d in DOMAINS)
    return json.loads(verified("schemas.json", SPEC))[d - 30]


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
    p = spec(31)
    return bind(release(31), p["parent_table"], tuple(p["parent_fields"]), tuple(p["zones"]), SPEC)


def catalog(d: int) -> Catalog:
    _check(d in DOMAINS)
    return linked().catalog if d == 31 else typed_requests.catalog(d)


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
    if d == 31:
        _check(value == related_planner.context(linked()))
    return value


def glossary(d: int) -> str:
    return related_planner.glossary(linked()) if d == 31 else release(d).glossary()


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
    if d == 31:
        return related_planner.request(job["question"], linked(), job.get("hint"))
    return ordered_events.request(job["question"], release(d), job.get("hint"))


def peer(job: dict) -> dict:
    return dict(arm=job["arm"], context=context(job["domain"]), question=question(job) + FORMAT)


def validate(job: dict, body: dict) -> None:
    d = job["domain"]
    content = "\n".join(m["content"] for m in body["messages"])
    _check(all(content.count(item) == 1 for item in (context(d), glossary(d), job["question"])))
    _check(len(compact(body).encode()) <= 8500)


def render(jobs: list[dict]) -> list[dict]:
    queue = [dict(j, arm="ranked") if j["arm"] == "composed" else j for j in jobs]
    return templates(queue, "SELECT count(*) FROM memory.ops.synthetic", own, peer, validate)


def schedule() -> list[dict]:
    verified("protocol.md", PROTOCOL)
    bank = json.loads(verified("questions.json", BANK))
    jobs = []
    for d, questions in zip(DOMAINS, bank, strict=True):
        _check(len(questions) == len(set(questions)) == 40)
        positions = list(range(40))
        Random(37100 + d).shuffle(positions)
        for pos, i in enumerate(positions):
            for j in range(4):
                jobs.append(dict(arm=ARMS[(pos + j) % 4], id=f"{d}-{i:02}", domain=d, question=questions[i]))
    _check(len(jobs) == 320)
    return jobs


def hints(job: dict) -> tuple[str, ...]:
    if job["arm"] != "composed":
        return ("result",)
    return ("structure",) if job["domain"] == 31 else ("derive", "group", "filter", "result", "window")


def variants(jobs: list[dict]) -> list[dict]:
    return [dict(j, hint=h) for j in jobs for h in hints(j)]


def freeze() -> None:
    base = Path(__file__).resolve().parents[1]
    for name, pin in FROZEN.items():
        _check(_sha((base / name).read_text(encoding="utf-8")) == pin)


FROZEN = {
    "ontaix_engine/analytics/calculation.py": (
        "50722467594abca94642ce5e79dd30f30947cba258f0a5e9287d3a6ebb669a3b"
    ),
    "ontaix_engine/analytics/calculation_planner.py": (
        "162f13e0e233b8a870b96735a11dd4464bc13db59657dcca2033b470abbaca21"
    ),
    "ontaix_engine/analytics/expressions.py": (
        "13f56b9c9965c614d58d2c3f8b6146e1296fb4e01748d53d5f63745310b1bce4"
    ),
    "ontaix_engine/analytics/contracts.py": (
        "f8cfd7dcf9a9a1cb49787eac4316b4edadb9a6300c0364a81e85c52fc8a1dcfc"
    ),
    "ontaix_engine/analytics/feedback.py": (
        "a20ec01b9c9a18edb1fcf0e4149fc673b45ff40ba763004b5de49d478c58df0d"
    ),
    "ontaix_engine/analytics/ordered_events.py": (
        "3162c56172ba57a918ec4abc922c93544546aa577d0ce6d485fbebcb23b82830"
    ),
    "ontaix_engine/analytics/guided_events.py": (
        "9318829d4be027a3bf786a2c19b95a5cdfcb9c315f2fc8355089479b17fa8312"
    ),
    "ontaix_engine/analytics/related.py": (
        "8a8b7bcac7de61fab51a32253c57ca09ad315d3f2b912a45f6c274401d0c0fd0"
    ),
    "ontaix_engine/analytics/related_planner.py": (
        "700f069a26fe44adc07b1fba559f6dac49aadd441ed4743d37c77359a64ad765"
    ),
    "trial/guided_policy.py": ("ad50712f62e3d148300f38e4240d34fdc6584fce56f88840c717e635ac3f709f"),
    "trial/meter_peers.py": ("d29b95050d0d3cfcbfa2a6f8fd430e8a9ef5a0691879f164098208c91218a39d"),
    "trial/meter_order.py": ("b243044b284c2ea57e0b473cc36eb4f2cf885096f2010538f032a841862c53a0"),
    "ontaix_engine/native/prompts.py": ("e71442c215a97769276ee2d9345a4094cd490ecce6b2f0abb917f67a03c3a851"),
    "ontaix_engine/native/aggregate.py": ("d3f2cef88e705e7843e1b5250725cd93e9ef6fc54968ec8c5166ae1068dcc46a"),
}


if __name__ == "__main__":
    freeze()
    jobs = schedule()
    for batch, pin in ((jobs, FIRST), (variants(jobs), VARIANTS)):
        bodies = render(batch)
        _check(_sha(compact(bodies)) == pin)
        print(len(bodies), pin, max(len(compact(body).encode()) for body in bodies))
