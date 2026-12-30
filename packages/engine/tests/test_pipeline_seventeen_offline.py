"""One offline pass of the thirteenth comparison through every reader of a native record, on a
stand-in deployment that replies in the plan algebra: generate with its two checks, collection,
the locked inputs with the confirmation of every record, and the grading on the SQLite read path,
primary populations and witnesses. The bank, the references and the witnesses are stand-ins in a
temporary folder; nothing here is a question, a reference or a witness of the study. The reads on
Trino and their audit need a coordinator and are not part of this pass.

The framework interpreters are read from PIPELINE_SEVEN_MARKET, PIPELINE_SEVEN_HAYSTACK and
PIPELINE_SEVEN_PYDANTIC; the test is skipped where they are not given."""

import json
import os
from pathlib import Path

import pytest

from ontaix_engine.analytics.related import RelatedRelease
from tests.test_pipeline_seventeen_study import (
    GAPS,
    STAND_IN_PYTHON,
    STAND_IN_SQLITE,
    STAND_IN_WITNESSES,
    _study,
)
from trial import pipeline_seven_model as hosted
from trial import pipeline_seventeen_bound
from trial import pipeline_seventeen_inputs as inputs
from trial import pipeline_seventeen_score as verdicts
from trial import pipeline_seventeen_study as study
from trial.pipeline_seventeen_fixtures import DOMAINS, binding
from trial.portable_truth import COUNTER
from trial.postgres_load import _sha

seven = pipeline_seventeen_bound.module("pipeline_seven")
grading = pipeline_seventeen_bound.module("pipeline_seven_score")
local = pipeline_seventeen_bound.module("pipeline_seven_local")
order = pipeline_seventeen_bound.module("portable_replay").order
NAMES = dict(
    langchain="PIPELINE_SEVEN_MARKET",
    llamaindex="PIPELINE_SEVEN_MARKET",
    haystack="PIPELINE_SEVEN_HAYSTACK",
    pydantic_ai="PIPELINE_SEVEN_PYDANTIC",
)


@pytest.fixture
def verified(monkeypatch):
    """The verified history, served without verifying the earlier studies again in the test."""
    known = frozenset(inputs.history())
    monkeypatch.setattr(inputs, "history", lambda: set(known))


def _interpreters() -> dict[str, Path]:
    missing = sorted({name for name in NAMES.values() if not os.environ.get(name)})
    if missing:
        pytest.skip("No interpreter given for the frameworks: " + ", ".join(missing))
    return {arm: Path(os.environ[name]) for arm, name in NAMES.items()}


def _event(domain: int):
    release = binding(domain)
    return release.detail if isinstance(release, RelatedRelease) else release


def _reply(text: str) -> dict:
    return dict(
        choices=[dict(message=dict(role="assistant", content=text), finish_reason="stop", index=0)],
        usage=dict(prompt_tokens=900, completion_tokens=30),
    )


ORDINALS = ("first", "second", "third", "fourth", "fifth")


def _bank() -> list[dict]:
    """Questions of a plain count that the route drafts as `plain_count`, and one of a missing fact."""
    bank = []
    for d in DOMAINS:
        question = study.plain_count(d)[0]
        for i in range(4):
            bank.append(
                dict(domain=d, index=i, question=question[:-1] + f", as the {ORDINALS[i]} figure of the day?")
            )
        bank.append(
            dict(
                domain=d,
                index=4,
                question=f"What was the {GAPS[str(d)][0]} of the rows, as the fifth figure?",
            )
        )
    return bank


def _deployment(log: list[tuple[str, int]], bank: list[dict]):
    """A stand-in deployment: the draft of the native route gets the algebra plan of a plain count,
    or the name of the missing fact on index 4; its comparison agrees; a framework gets a count."""

    def send(request: dict) -> dict:
        rendered = "\n".join(m["content"] for m in request["messages"])
        (domain, index) = next((q["domain"], q["index"]) for q in bank if q["question"] in rendered)
        if request["max_completion_tokens"] == 400:
            log.append(("compare", domain))
            return _reply(json.dumps({"same": True}))
        if "THE PLAN LANGUAGE" in rendered:
            log.append(("draft", domain))
            if index == 4:
                return _reply(json.dumps({"missing": GAPS[str(domain)][0]}))
            return _reply(json.dumps(study.plain_count(domain)[1]))
        log.append(("framework", domain))
        return _reply(f"SELECT count(*) FROM {_event(domain).table}")

    return send


def test_an_algebra_record_meets_every_offline_reader_of_a_native_record(tmp_path, monkeypatch, verified):
    interpreters = _interpreters()
    bank = _bank()
    root, home = _study(tmp_path, monkeypatch, bank)
    for name, text in (
        ("pipeline_seventeen_python.py", STAND_IN_PYTHON),
        ("pipeline_seventeen_sqlite.py", STAND_IN_SQLITE),
        ("pipeline_seventeen_witnesses.py", STAND_IN_WITNESSES),
    ):
        (home / name).write_text(text.lstrip(), encoding="utf-8")
    (root / "targets.json").write_text(json.dumps(inputs.values()), encoding="utf-8")
    jobs, context = inputs.register("abcdef1")
    with seven.Peers(interpreters) as peers:
        pins = seven.seal(jobs, seven.templates(jobs, peers))
    (root / "requests.json").write_text(json.dumps(dict(context, order=pins["order"])), encoding="utf-8")
    # The manifest of this temporary folder is not the registered one: the rest of `locked` runs.
    monkeypatch.setattr(study, "locked", inputs.registered)
    out = tmp_path / "captures"
    out.mkdir()
    log: list[tuple[str, int]] = []
    # Generate, with its checks of the request and of the screen.
    assert study.generate(out, interpreters, _deployment(log, bank), hosted.Ledger(5.0)) == 90
    assert {kind for kind, _ in log} == {"draft", "compare", "framework"}
    # Collection, the decisions and the transcript of every call.
    rows = study.collect(out, interpreters)
    raw = "".join(
        json.dumps(r, ensure_ascii=True, sort_keys=True, separators=(",", ":")) + "\n" for r in rows
    )
    pin = seven.keep(out, rows)
    kept = (out / "decisions.jsonl").read_text(encoding="utf-8")
    assert _sha(kept) == pin and study.transcripts(out, jobs, rows)
    native = [r for r in rows if r["arm"] == "native" and r["index"] < 4]
    assert len(native) == 15 and all(r["kind"] == "sql" and "typed" in r for r in native)
    assert {r["domain"] for r in native} == set(DOMAINS)
    assert all(r["kind"] == "gap" for r in rows if r["arm"] == "native" and r["index"] == 4)
    # The locked inputs: every record is confirmed, a native one by compiling its plan again.
    locked_jobs, records, refusals, primary, witness = study.locked_inputs(kept, pin)
    assert records == rows and raw
    seven.confirm_all(locked_jobs, records)
    # The order of the reads on Trino holds every native calculation on every primary population.
    scheduled = [(d, s, r["job"]) for d, s, _, r in order(records, False) if r["arm"] == "native"]
    assert len(scheduled) == 15 * 8
    # The grading on the SQLite read path, primary populations and witnesses.
    reader = local.Local(inputs.population)
    try:
        first, extra = grading.grade(locked_jobs, records, refusals, primary, witness, reader.execute)
    finally:
        reader.close()
    assert not reader.not_run
    cells = [
        c
        for case in first["cases"]
        for c in case["populations"]
        if case["arm"] == "native" and case["index"] < 4
    ]
    assert len(cells) == 15 * 8 and all(c["status"] in ("correct", "wrong_number") for c in cells)
    for case in first["cases"]:
        if case["arm"] != "native" or case["index"] == 4:
            continue
        state = _event(case["domain"]).states[0][1]
        for cell in case["populations"]:
            visible, _ = inputs.population(case["domain"], cell["seed"])
            assert cell["observed"] == sum(row[3] == state for row in visible[-1])
    witnessed = [c for c in extra["cells"] if c["arm"] == "native"]
    assert witnessed and all(
        c["seed"] == COUNTER and c["status"] in ("correct", "wrong_number") for c in witnessed
    )
    result = verdicts.table(records, first, extra)
    assert set(result["criteria"]) == set(verdicts.CRITERIA)
