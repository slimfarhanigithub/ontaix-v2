"""One opportunity per path, preflight before dispatch, and a separate stability sample."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from random import Random

from ontaix_engine.analytics import scoped_draft
from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.related_planner import glossary
from ontaix_engine.models.catalog import Catalog
from ontaix_engine.models.draft import DraftRefused
from trial.meter_order import FORMAT
from trial.meter_requests import Capture, Source, engine, templates
from trial.postgres_load import _check, _sha
from trial.related_data import bind
from trial.suggestion_catalog import compact

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/scoped-holdout"
DOMAINS = (34, 35, 36, 37)
PAIRED = (35, 37)
ARMS = ("native", "langchain", "llamaindex")
SPEC = "6aef94d3da3a5ebc9276f1b89b95a52f8e5e7ca0287bb1e69daf9a1c383af671"
PROTOCOL = "ebb6270340396894332182eade4f7e33ccfd1b5958e8a98c476fd5db05b439f0"
BANK = "678f146fa9b661da61ea3d94510c870f8a7986c56f9c04fe602d3627487f8b22"
BODIES = "5c50a29e0564f16dfb880cc6ce970236351b4727369a0e036e0d3f9814dce64e"
ORDER = "8bbb3e017088580dfa0bcf9d096f3a71e07fa2d5756be51dec6bcc4924567a06"


def verified(name: str, pin: str, *, folder: Path = ROOT) -> str:
    data = (folder / name).read_text(encoding="utf-8")
    _check(_sha(data) == pin)
    return data


def registered(name: str, pin: str) -> str:
    return verified(name, pin, folder=ROOT.parent / "scoped-drafting")


def spec(d: int) -> dict:
    _check(d in DOMAINS)
    p = json.loads(registered("releases.json", SPEC))[d - 34]
    _check(p["domain"] == d and (d in PAIRED) == ("parent_table" in p))
    return p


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
def linked(d: int) -> RelatedRelease:
    _check(d in PAIRED)
    p = spec(d)
    return bind(release(d), p["parent_table"], tuple(p["parent_fields"]), tuple(p["zones"]), SPEC)


def binding(d: int) -> EventRelease | RelatedRelease:
    return linked(d) if d in PAIRED else release(d)


@lru_cache
def catalog(d: int) -> Catalog:
    return scoped_draft._catalog(scoped_draft._checked(binding(d)))


class Scoped(Source):
    def __init__(self, d: int):
        self.domain = d

    def tables(self, refs):
        tables = catalog(self.domain).tables
        _check(refs == tuple(t.ref for t in tables))
        return list(tables)

    def plan(self, sql: str) -> str | None:
        raise AssertionError("A template must never reach planning")


@lru_cache
def context(d: int) -> str:
    return engine(Capture(), Scoped(d))._catalog_context(catalog(d))[0]


def question(job: dict) -> str:
    r = binding(job["domain"])
    text = glossary(r) if isinstance(r, RelatedRelease) else r.glossary()
    return job["question"] + " " + text + scoped_draft._RULES


def own(job: dict) -> dict:
    _check(job["arm"] == "native" and not job["skip"])
    model = Capture()
    d = job["domain"]
    result = scoped_draft.draft_scalar(job["question"], binding(d), model, Scoped(d))
    _check(isinstance(result, DraftRefused) and result.failed and result.attempts == 1)
    if model.body is None:
        raise ValueError("Missing native template")
    return model.body


def peer(job: dict) -> dict:
    _check(job["arm"] in ARMS[1:] and not job["skip"])
    return dict(arm=job["arm"], context=context(job["domain"]), question=question(job) + " " + FORMAT)


def validate(job: dict, body: dict) -> None:
    content = "\n".join(m["content"] for m in body["messages"])
    _check(content.count(context(job["domain"])) == content.count(question(job)) == 1)
    _check(len(compact(body).encode()) <= 8500 and not {"tools", "functions"} & body.keys())


def render(jobs: list[dict]) -> list[dict]:
    return templates(jobs, "SELECT count(*) FROM memory.ops.synthetic", own, peer, validate)


def opportunities() -> list[dict]:
    registered("prospective.md", PROTOCOL)
    banks = json.loads(verified("questions.json", BANK))
    first = []
    repeat = []
    for d, bank in zip(DOMAINS, banks, strict=True):
        _check(len(set(bank)) == len(bank) == 20)
        indices = list(range(20))
        Random(64100 + d).shuffle(indices)
        for pos, i in enumerate(indices):
            q = bank[i]
            skip = scoped_draft.location_gap(q, binding(d))
            if skip:
                model = Capture()
                result = scoped_draft.draft_scalar(q, binding(d), model, Scoped(d))
                _check(model.body is None and isinstance(result, DraftRefused) and not result.failed)
                _check(
                    isinstance(result, DraftRefused) and result.attempts == 0 and result.missing == (skip,)
                )
            for j in range(3):
                arm = ARMS[((d - 34) * 20 + pos + j) % 3]
                item = dict(
                    arm=arm, id=f"{d}-{i:02}", domain=d, question=q, effort="low", repeat=False, skip=skip
                )
                first.append(item)
                if pos < 2:
                    repeat.append(dict(item, repeat=True))
    _check(len(first) == 240 and len(repeat) == 24)
    return first + repeat


def schedule() -> list[dict]:
    items = opportunities()
    _check(_sha(compact(items)) == ORDER)
    return [j for j in items if not j["skip"]]


def freeze() -> None:
    base = Path(__file__).resolve().parents[1]
    for name, pin in FROZEN.items():
        _check(_sha((base / name).read_text(encoding="utf-8")) == pin)


def verify_templates(jobs: list[dict]) -> list[dict]:
    freeze()
    _check(jobs == schedule())
    bodies = render(jobs)
    _check(_sha(compact(bodies)) == BODIES)
    first = {(j["arm"], j["id"]): b for j, b in zip(jobs, bodies, strict=True) if not j["repeat"]}
    _check(all(first[j["arm"], j["id"]] == b for j, b in zip(jobs, bodies, strict=True)))
    return bodies


FROZEN = {
    "ontaix_engine/analytics/scoped_draft.py": (
        "57e40a3bc10f2f0ce8574e450ec7bfba80b3e43c13f458203e844a439fac2780"
    ),
    "ontaix_engine/analytics/contracts.py": (
        "f8cfd7dcf9a9a1cb49787eac4316b4edadb9a6300c0364a81e85c52fc8a1dcfc"
    ),
    "ontaix_engine/analytics/related.py": (
        "8a8b7bcac7de61fab51a32253c57ca09ad315d3f2b912a45f6c274401d0c0fd0"
    ),
    "ontaix_engine/analytics/related_planner.py": (
        "700f069a26fe44adc07b1fba559f6dac49aadd441ed4743d37c77359a64ad765"
    ),
    "ontaix_engine/native/aggregate.py": ("d3f2cef88e705e7843e1b5250725cd93e9ef6fc54968ec8c5166ae1068dcc46a"),
    "ontaix_engine/native/prompts.py": ("e71442c215a97769276ee2d9345a4094cd490ecce6b2f0abb917f67a03c3a851"),
    "ontaix_engine/native/native_engine.py": (
        "e50113363245cbb42e444d00af52f833e3cd128efe670e8cf33da3747693d2f0"
    ),
    "ontaix_engine/native/chat_model.py": (
        "99cd415531dcea11f8ec382ecdad64e0a8186a4f7e2668a02029a10575e41288"
    ),
    "ontaix_engine/validation.py": ("3a3c4c5ad0c8bc2f844a77553dede0a4085a1b9dfeabc03260eb8e3624d83599"),
    "ontaix_engine/draft_sources.py": ("88b180a3117ee881cc2a2da35fd3a7bf3e3d7f76be048bdbbf312c492daa15b5"),
    "trial/meter_peers.py": "d29b95050d0d3cfcbfa2a6f8fd430e8a9ef5a0691879f164098208c91218a39d",
    "trial/meter_requests.py": "c4e5d991c9446036069d6c772d4df0317f0e89d9fe4f04198ce5e036d249e69f",
    "trial/meter_order.py": "b243044b284c2ea57e0b473cc36eb4f2cf885096f2010538f032a841862c53a0",
    "trial/shape_policy.py": "d346e0d71f011c55959eed8490a6f4d0b82cdae68e990be8383fb92bb7e93a6b",
    "trial/related_fixture.py": "e120b88edd4f7867f6f9eae818d1e3d47d23cb1a6f7375a3fad566a39c0a9b0c",
    "trial/related_data.py": "c1bf74404465696fab0b13db75e3f6df2c70f9b0c4151c8d0f01a752dbf7f99c",
    "trial/ledger_score.py": "e61d20a8bd69f4192e1dd3350a52313a12c43ef8338a267612a09fa7d148348b",
    "trial/effort_rounds.py": "0b3b408118420832aa9681f2928c22302b1741b814923eab9ebda90517e561e2",
    "trial/holdout_parcels.py": "35f1db7ee7dd92bf6772f3cccc9248a487dba897ac738865325813109383d541",
    "trial/holdout_productions.py": "374635ad5bc1ef70ab9aac53f4b293c303332848a758472b4a1b6df4596f6289",
    "trial/holdout_meters.py": "a3531aa4b7ec40d3b10c70c1cae28640a6221ac4f0e0620a68d0dc76f8648d4b",
    "trial/holdout_agreements.py": "00c845fe739f50809f71e5f53a41e8c7e279cca165422a68d26ef132c88da6d9",
    "trial/holdout_population.py": "b655aaecdf8c3b5ce2c5e577a9ff4d02a13bd69dba1e646b2707addb5cef8626",
    "trial/holdout_data.py": "694d813f3629ec2d8ea7da32547101370640084a13893baaf6141fbc6aa9f5b6",
    "trial/holdout_truth.py": "93d39b4d1ee3ba81bdce5fdbea05ebe19f80077a3d9c3e3b827860e469aa668a",
    "trial/holdout_policy.py": "ad29015dea4d002675821822ddf1b88e95d9d151f970fee88fb855c00a806631",
    "trial/holdout_budget.py": "ec90b998850a972b6acc9f91fccb827dd429661816f576d2ee0c555fa75d2839",
}


if __name__ == "__main__":
    packets = verify_templates(schedule())
    print(len(packets), BODIES, max(len(compact(body).encode()) for body in packets))
