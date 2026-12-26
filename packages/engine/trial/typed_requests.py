"""Release-only transports for the synthetic typed-plan comparison."""

from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path
from random import Random

from ontaix_engine.analytics.contracts import EventRelease
from ontaix_engine.analytics.planner import request
from ontaix_engine.models.catalog import (
    Catalog,
    CatalogColumn,
    CatalogTable,
    ConceptBinding,
    PropertyBinding,
    TableRef,
)
from trial.meter_order import COMMON, FORMAT
from trial.meter_requests import Capture, Source, engine, templates
from trial.postgres_load import _check, _sha
from trial.suggestion_catalog import compact

ROOT = Path(__file__).resolve().parents[3] / "docs/trials/T-001/typed-analytics"
ARMS = ("native", "typed", "langchain", "llamaindex")
RELEASES = "f3b7adbb1ba571f9bd161dc9736ccd5b401a2fdfc0516e01c048bf8b67fa0caa"
PROMPTS = "71df2b0e8738a595a9b302f5832dcde780706d7fa05962e3e27aa363e0051ac8"
TYPES = ("bigint", "bigint", "date", "varchar", "bigint", "bigint", "varchar", "varchar", "boolean")
SEEDS = (1977, 6113, 9109)


def verified(name: str, pin: str) -> str:
    data = (ROOT / name).read_text(encoding="utf-8")
    _check(_sha(data) == pin)
    return data


@lru_cache
def packets() -> list[dict]:
    return json.loads(verified("releases.json", RELEASES))


@lru_cache
def release(domain: int) -> EventRelease:
    if domain == 30:
        from trial.shape_requests import release as single

        return single(domain)
    if domain in (28, 29):
        from trial import guided_requests as guided

        revision = guided.REVISION
        p = json.loads(guided.verified("releases.json", revision))[domain - 28]
    elif domain in (26, 27):
        from trial import ledger_requests as ledger

        revision = ledger.REVISION
        p = json.loads(ledger.verified("releases.json", revision))[domain - 26]
    elif domain in (24, 25):
        from trial import blind_requests as blind

        revision = blind.REVISION
        p = json.loads(blind.verified("releases.json", revision))[domain - 24]
    elif domain >= 20:
        from trial.typed_challenge import EXTRA

        revision = EXTRA
        p = json.loads(verified("extra-releases.json", EXTRA))[domain - 20]
    else:
        revision = RELEASES
        p = packets()[domain]
    return EventRelease(
        table="memory.ops." + p["table"],
        scope="trial",
        revision=revision,
        entity=p["entity"],
        item=p["item"],
        flag=p["flag"],
        definition=p["definition"],
        fields=(*p["columns"], "verified_condition"),
        states=tuple(map(tuple, p["states"])),
        areas=tuple(p["areas"]),
        permitted_areas=tuple(p["areas"]),
    )


@lru_cache
def catalog(domain: int) -> Catalog:
    return event_catalog(release(domain))


def event_catalog(r: EventRelease) -> Catalog:
    ref = TableRef(source="memory", schema_name="ops", table=r.table.split(".")[2])
    table = CatalogTable(
        ref=ref, columns=tuple(CatalogColumn(name=n, type=t) for n, t in zip(r.fields, TYPES, strict=True))
    )
    return Catalog(
        concepts=(ConceptBinding(concept="Event", table=ref, key=(r.fields[0],)),),
        properties=tuple(
            PropertyBinding(concept="Event", property=label, column=n, states=r.states if j == 3 else ())
            for j, (n, label) in enumerate(
                zip(
                    r.fields,
                    ("ID", "Parent ID", "Day", "Status", "Quantity", "Cents", "Note", "Area", "Verified"),
                    strict=True,
                )
            )
        ),
        tables=(table,),
    )


class ScopedSource(Source):
    def __init__(self, domain: int):
        self.domain = domain

    def tables(self, refs):
        tables = catalog(self.domain).tables
        _check(refs == (tables[0].ref,))
        return list(tables)


@lru_cache
def context(domain: int) -> str:
    return engine(Capture(), ScopedSource(domain))._catalog_context(catalog(domain))[0]


def schedule() -> list[dict]:
    verified("protocol.md", "adfc850302ff7fae3de7134c31973afb364211e536229dc27fb9dee9a108e0c8")
    jobs = []
    for d, p in enumerate(packets()):
        _check(len(p["questions"]) == 30)
        positions = list(range(30))
        Random(1811 + d).shuffle(positions)
        for i, k in enumerate(positions):
            for j in range(4):
                jobs.append(
                    dict(arm=ARMS[(i + j + d) % 4], domain=d, id=f"{d:02}-{k:02}", question=p["questions"][k])
                )
    _check(len(jobs) == 2400)
    return jobs


def question(job: dict) -> str:
    return job["question"] + " " + release(job["domain"]).glossary() + " " + COMMON


def native_body(job: dict) -> dict:
    d = job["domain"]
    if job["arm"] == "typed":
        return request(job["question"], context(d), release(d))
    chat = Capture()
    engine(chat, ScopedSource(d)).draft_query(question(job), catalog(d))
    if chat.body is None:
        raise ValueError("Missing request")
    return chat.body


def peer_job(job: dict) -> dict:
    return dict(arm=job["arm"], context=context(job["domain"]), question=question(job) + FORMAT)


def validate(job: dict, body: dict) -> None:
    rendered = "\n".join(m["content"] for m in body["messages"])
    d = job["domain"]
    _check(all(rendered.count(s) == 1 for s in (job["question"], context(d), release(d).glossary())))
    _check(len(compact(body).encode()) < 3900)


def render() -> list[dict]:
    jobs = schedule()
    queue = [dict(j, arm="ranked") if j["arm"] == "typed" else j for j in jobs]

    def own(j):
        return native_body(dict(j, arm="typed") if j["arm"] == "ranked" else j)

    bodies = templates(queue, "SELECT count(*) FROM memory.ops.synthetic", own, peer_job, validate)
    _check(_sha(compact(bodies)) == PROMPTS)
    return bodies
