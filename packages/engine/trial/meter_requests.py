"""Reproduce the 120 meter requests offline. No owner rules or model access."""

from __future__ import annotations

import subprocess
from typing import Any

from ontaix_engine import create_engine
from ontaix_engine.models.catalog import Catalog
from ontaix_engine.native import prompts
from ontaix_engine.native.chat_model import ChatModelError
from ontaix_engine.native.native_engine import _answerability
from ontaix_engine.provider_json import decode_response, unit_score
from trial.meter_order import COMMON, FORMAT, REF, RELEASE, TABLE, schedule
from trial.suggestion_catalog import check, compact, digest
from trial.suggestion_protocol import ENGINE, peer_command, peer_environment
from trial.trino_source import TrinoMetadataSource


class Source(TrinoMetadataSource):
    def tables(self, refs):
        check(refs == (REF,))
        return [TABLE]

    def draft_profile(self, table):
        return None

    def query(self, sql):
        raise AssertionError("This capture cannot execute SQL.")


class Capture:
    body: dict | None = None

    def complete_json(self, system, user):
        check(self.body is None and system == prompts.DRAFT_QUERY)
        self.body = {
            "messages": [dict(role="system", content=system), dict(role="user", content=user)],
            "response_format": {"type": "json_object"},
        }
        raise ChatModelError("Offline template capture.")


def engine(chat: Any, source: Source):
    return create_engine(chat, source, max_attempts=1, single_aggregate=True)


def context() -> str:
    return engine(Capture(), Source())._catalog_context(RELEASE)[0]


def native_body(job: dict) -> dict:
    chat = Capture()
    engine(chat, Source()).draft_query(job["question"] + " " + COMMON, RELEASE)
    if chat.body is None:
        raise ValueError("No drafting request.")
    return chat.body


def peer_job(job: dict) -> dict:
    check(job["arm"] in ("langchain", "llamaindex"))
    return dict(arm=job["arm"], context=context(), question=job["question"] + " " + COMMON + FORMAT)


def command() -> list[str]:
    return peer_command()[:-1] + ["trial.meter_peers"]


def validate(job: dict, body: dict) -> None:
    rendered = "\n".join(m["content"] for m in body["messages"])
    check(rendered.count(job["question"]) == rendered.count(context()) == 1)
    check(rendered.count(COMMON) == 1 and len(compact(body).encode()) < 4800)
    if job["arm"] == "native":
        check(body == native_body(job))
    else:
        check(set(body) == {"messages"} and rendered.count(peer_job(job)["question"]) == 1)


def parsed(raw: str | None, release: Catalog = RELEASE) -> dict:
    try:
        proposal = decode_response(raw or "")
        if isinstance(proposal, dict) and _answerability(proposal, release) is not None:
            fields = {k: v for k, v in proposal.items() if k in {"answerable", "sql", "missing"}}
            if fields.get("sql") is not None and not isinstance(fields["sql"], str):
                return dict(failed="unusable")
            if "confidence" in proposal:
                score = unit_score(proposal["confidence"])
                fields["confidence"] = float(score) if score is not None else None
            return dict(proposal=fields)
    except ValueError:
        pass
    return dict(failed="unusable")


def templates(jobs: list[dict], sample: str, native, peer, verify) -> list[dict]:
    packets = []
    for job in jobs:
        if job["arm"] in {"langchain", "llamaindex"}:
            packets.extend((compact(peer(job)), compact(dict(text=sample))))
    run = subprocess.run(
        command(),
        cwd=ENGINE,
        env=peer_environment(),
        encoding="utf-8",
        timeout=90,
        check=True,
        input="\n".join(packets) + "\n",
        capture_output=True,
    )
    stream = iter(decode_response(line) for line in run.stdout.splitlines())
    bodies = []
    for job in jobs:
        if job["arm"] in {"native", "ranked"}:
            body = native(job)
        else:
            body = next(stream)["request"]
            check(next(stream) == {"sql": sample})
        verify(job, body)
        bodies.append(body)
    check(next(stream, None) is None)
    return bodies


def render() -> list[dict]:
    bodies = templates(
        schedule(), "SELECT count(*) FROM memory.ops.readings", native_body, peer_job, validate
    )
    check(digest(compact(bodies)) == "5f1962487a458405156210c141838c377a84f2ced53325ba635c3e9e41cc9c57")
    return bodies


if __name__ == "__main__":
    import json

    from trial.meter_order import verified
    from trial.meter_score import EVENTS

    bodies = render()
    starts = [json.loads(line) for line in verified("events.jsonl", EVENTS).splitlines()[::2]]
    check([digest(compact(body)) for body in bodies] == [s["prompt_sha256"] for s in starts])
    print(len(bodies), digest(compact(bodies)), max(len(compact(body)) for body in bodies))
