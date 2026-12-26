"""Reproduce the registered integer study's inputs without provider or data access."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from random import Random

from ontaix_engine.analytics import scoped_draft
from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.precise_draft import GUIDANCE, draft_integer
from ontaix_engine.analytics.ranked_window import INSTRUCTIONS
from ontaix_engine.analytics.related import RelatedRelease
from ontaix_engine.analytics.related_planner import glossary
from ontaix_engine.models.draft import DraftRefused
from ontaix_engine.native import prompts
from ontaix_engine.native.chat_model import ChatModelError
from trial.holdout_requests import ARMS, verified
from trial.holdout_requests import freeze as older
from trial.meter_requests import Source, engine, templates
from trial.postgres_load import _check, _sha
from trial.related_data import bind
from trial.suggestion_catalog import compact

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/integer-holdout"
REGISTERED = ROOT.parent / "precise-integers"
DOMAINS = (38, 39, 40)
PAIRED = (39,)
SPEC = "42180927b410e42538338ac786c2391979c4c1fc82e248546f48cfe7f41798c2"
PROTOCOL = "993d7d7701b607d52f6c9c4ace3aa40d4be8a75a33d37f9b9c60da84eb44ef6b"
BANK = "a1adcdecdd3ab1e138b419e64cc1f5e7ac7562e56a3131fb058ddea82d413cfe"
ORDER = "89e9f72ecc94192d5610fd1ed1074586f141778eea04621a1130b92f8376a471"
BODIES = "bd9272f80073aa9a8d9ae6549daeb7251dea596d050c0750e1ed644f1cb7c004"
PINS = {
    "ontaix_engine/analytics/precise_draft.py": (
        "f79a4c5758e7c852fecc416c92e3672bf20fd2463d545ccaa46ef5a0b87f18a8"
    ),
    "ontaix_engine/analytics/ranked_window.py": (
        "1bd49c40f5f3d149d2c8caeb90d15cfd8c752d906da0987c05f6335378f0637f"
    ),
    "ontaix_engine/provider_json.py": "466972a248cd003f28769e641e4c126346f1da7b2a4363d86e4b04b9e176acb6",
    "trial/holdout_requests.py": "347a995a5ea78b224ca3372257b59a9d2da1811ef6514c9bdd2edde37eafc9a8",
}
PEER_FORMAT = "Return just SQL, or REFUSE followed by a colon and the missing fact."
PEER_WINDOW = " For a window proposal only, return the single JSON object above, without any SQL."


def freeze() -> None:
    older()
    for path, pin in PINS.items():
        verified(path, pin, folder=Path(__file__).resolve().parents[1])
    verified("prospective.md", PROTOCOL, folder=REGISTERED)
    verified("releases.json", SPEC, folder=REGISTERED)
    verified("questions.json", BANK, folder=ROOT)


def spec(d: int) -> dict:
    _check(d in DOMAINS)
    result = json.loads(verified("releases.json", SPEC, folder=REGISTERED))[d - 38]
    _check(result["domain"] == d and (d in PAIRED) == ("parent_table" in result))
    return result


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
    p = spec(d)
    _check(d in PAIRED)
    return bind(release(d), p["parent_table"], tuple(p["parent_fields"]), tuple(p["zones"]), SPEC)


def binding(d: int) -> EventRelease | RelatedRelease:
    return linked(d) if d in PAIRED else release(d)


@lru_cache
def catalog(d: int):
    return scoped_draft._catalog(scoped_draft._checked(binding(d)))


class Scoped(Source):
    def __init__(self, d: int):
        self.domain = d

    def tables(self, refs):
        tables = catalog(self.domain).tables
        _check(refs == tuple(t.ref for t in tables))
        return list(tables)

    def plan(self, sql):
        raise AssertionError("Offline templates cannot plan")


def guidance(d: int) -> str:
    return GUIDANCE if d in PAIRED else GUIDANCE + "\n" + INSTRUCTIONS


class Capture:
    body: dict | None = None

    def __init__(self, d: int):
        self.domain = d

    def complete_json(self, system, user):
        _check(self.body is None and system == prompts.DRAFT_QUERY + "\n" + guidance(self.domain))
        self.body = dict(
            messages=[dict(role="system", content=system), dict(role="user", content=user)],
            response_format=dict(type="json_object"),
        )
        raise ChatModelError("Offline template capture")


@lru_cache
def context(d: int) -> str:
    return engine(Capture(d), Scoped(d))._catalog_context(catalog(d))[0]


def question(job: dict) -> str:
    r = binding(job["domain"])
    text = glossary(r) if isinstance(r, RelatedRelease) else r.glossary()
    return job["question"] + " " + text + scoped_draft._RULES


def opportunities() -> list[dict]:
    freeze()
    banks = json.loads(verified("questions.json", BANK, folder=ROOT))
    first = []
    repeat = []
    for d, bank in zip(DOMAINS, banks, strict=True):
        _check(
            len(set(bank)) == len(bank) == 11
            and all(isinstance(q, str) and q.strip() == q and q for q in bank)
        )
        indices = list(range(11))
        Random(83200 + d).shuffle(indices)
        again = next(i for i in indices if i < 9)
        for pos, i in enumerate(indices):
            q = bank[i]
            skip = scoped_draft.location_gap(q, binding(d))
            if skip:
                model = Capture(d)
                result = draft_integer(q, binding(d), model, Scoped(d))
                _check(model.body is None and isinstance(result, DraftRefused) and not result.failed)
                _check(
                    isinstance(result, DraftRefused) and result.missing == (skip,) and result.attempts == 0
                )
            for offset in range(3):
                arm = ARMS[((d - 38) * 11 + pos + offset) % 3]
                item = dict(
                    arm=arm, id=f"{d}-{i:02}", domain=d, question=q, effort="low", repeat=False, skip=skip
                )
                first.append(item)
                if i == again:
                    repeat.append(dict(item, repeat=True))
    _check(len(first) == 99 and len(repeat) == 9)
    return first + repeat


def schedule() -> list[dict]:
    return [j for j in opportunities() if not j["skip"]]


def own(job: dict) -> dict:
    _check(not job["skip"] and job["arm"] == "native")
    d = job["domain"]
    capture = Capture(d)
    result = draft_integer(job["question"], binding(d), capture, Scoped(d))
    _check(isinstance(result, DraftRefused) and result.attempts == 1 and result.failed)
    if capture.body is None:
        raise ValueError("Missing request")
    return capture.body


def peer(job: dict) -> dict:
    _check(not job["skip"] and job["arm"] in ARMS[1:])
    d = job["domain"]
    suffix = PEER_FORMAT + ("" if d in PAIRED else PEER_WINDOW)
    return dict(arm=job["arm"], context=context(d), question=question(job) + " " + guidance(d) + " " + suffix)


def validate(job: dict, body: dict) -> None:
    d = job["domain"]
    text = "\n".join(m["content"] for m in body["messages"])
    _check(all(text.count(term) == 1 for term in (question(job), context(d), guidance(d))))
    _check(len(compact(body).encode()) <= 8500 and not {"tools", "functions"} & body.keys())


def render(jobs: list[dict]) -> list[dict]:
    _check(jobs == schedule())
    bodies = templates(jobs, "SELECT count(*) FROM memory.ops.synthetic", own, peer, validate)
    first = {(j["id"], j["arm"]): b for j, b in zip(jobs, bodies, strict=True) if not j["repeat"]}
    _check(all(first[j["id"], j["arm"]] == b for j, b in zip(jobs, bodies, strict=True)))
    return bodies


def verify_templates(jobs: list[dict]) -> list[dict]:
    _check(_sha(compact(opportunities())) == ORDER)
    batches = render(jobs)
    _check(_sha(compact(batches)) == BODIES)
    return batches
