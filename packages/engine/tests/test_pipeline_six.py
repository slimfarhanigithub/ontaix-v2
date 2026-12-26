"""Protocol regressions of the second multistage study. Invented envelopes and familiar wording only."""

import json

import pytest

from trial import compose_scope, pipeline_inputs, span_path
from trial import grounded_five as peers
from trial import pipeline_six as run
from trial import pipeline_six_inputs as inputs
from trial import span_evidence_choice_path as path
from trial.framework_compare import payload
from trial.portable_fixtures import binding
from trial.portable_requests import schedule
from trial.postgres_load import _sha
from trial.span_staged_plan import widened
from trial.suggestion_catalog import compact

COMPOSED = "Give the number of fabric batches that had a Tinted treatment."
PLAIN = "How many dye treatments were Fixed?"
MISSING = "How many managers signed work orders?"
OUTSIDE = "How many instrument checks in the Mesa network were Passed?"
WHOLE = (
    "How many instrument checks across the whole network were Passed?",
    "How many instrument checks in the entire network were Passed?",
)
OPEN = "How many weather stations had a Leak check?"
QUALIFIED = "For this quarter, how many fabric batches had more Tinted treatments than Rinsed treatments?"


def _job(question=PLAIN, d=51):
    return dict(domain=d, question=question, arm="native", skip=None, index=0, repeat=False)


def _parsed(job, message, metadata=None) -> dict:
    raw = compact(message)
    reply = payload(raw)
    if metadata is not None:
        reply["usage"] = metadata
    row = dict(
        job=_sha(compact(job)),
        request=_sha(compact(run.native(job))),
        text_sha=_sha(raw),
        arm="native",
        domain=job["domain"],
    )
    run._parse(job, row, reply, None)
    run.confirmed(row, job)
    return row


def _choice(job):
    choices = run.native(job)["response_schema"]["oneOf"]
    ids = next(x["properties"]["choice"]["enum"] for x in choices if "choice" in x["properties"])
    (ident,) = ids
    return dict(choice=ident)


def test_native_request_is_the_candidate_request_of_the_question_and_release():
    job = _job()
    locked = run.native(job)
    assert locked == peers._locked(path.request(PLAIN, binding(51)))
    assert set(locked) == {"messages", "response_schema", "grammar_sha"}
    assert PLAIN in locked["messages"][-1]["content"]
    assert len(compact(locked).encode()) <= 8500
    assert locked == run.native(dict(job, index=3, id="different", repeat=True, answer=77))
    with pytest.raises(ValueError):
        run.native(dict(job, arm="langchain"))
    with pytest.raises(ValueError):
        run.native(dict(job, skip="unsupported"))


@pytest.mark.parametrize(("question", "mode"), [(COMPOSED, "compose"), (PLAIN, "span")])
def test_audit_recompiles_the_bound_plan_and_rejects_all_substitutions(question, mode):
    job = _job(question)
    row = _parsed(job, _choice(job))
    release = binding(51)
    assert row["mode"] == mode
    assert row["kind"] == "sql" and row["sql"] == widened(row["typed"], release)
    plan = path.program(question, payload(compact(_choice(job))), release)
    assert plan is not None and row["sql"] == plan["sql"]
    assert row["attempted"] and row["selected"] == _choice(job)
    wrong = dict(choice="0" * 16)
    for change in (
        dict(roles={"new": True}),
        dict(report="wrong"),
        dict(report=None),
        dict(mode="wrong"),
        dict(typed=dict(row["typed"], result=["sum", "v0"])),
        dict(sql=row["sql"] + " ", draft_sha=_sha(row["sql"] + " ")),
        dict(rewritten=True),
        dict(selected=wrong, selection_sha=_sha(compact(wrong))),
        dict(selection_sha="0" * 64),
        dict(selection="rows"),
        dict(job="1" * 64),
        dict(request="2" * 64),
        dict(text_sha="0" * 64),
        dict(draft_sha="f" * 64),
        dict(attempted=False),
    ):
        with pytest.raises(ValueError):
            run.confirmed(dict(row, **change), job)


def test_prior_identity_fails_on_changed_request():
    old = _choice(_job())
    job = _job(PLAIN.replace("Fixed", "Rinsed"))
    assert _choice(job) != old
    row = _parsed(job, old)
    assert row["kind"] not in ("sql", "gap") and row["sql"] is None
    assert "selected" not in row


def test_refusal_proves_a_specific_missing_dependency_without_calculation():
    job = _job(MISSING, 52)
    row = _parsed(job, dict(missing="managers"))
    assert row["kind"] == "gap" and row["missing"] == ["managers"]
    assert not row["attempted"] and row["sql"] is None
    for change in (dict(missing=["customers"]), dict(typed={}), dict(attempted=True), dict(sql="SELECT 0")):
        with pytest.raises(ValueError):
            run.confirmed(dict(row, **change), job)
    unlisted = _parsed(job, dict(missing="customers"))
    assert unlisted["kind"] == "invalid" and "selected" not in unlisted


def test_written_statement_is_never_admitted_on_the_native_arm():
    for question, d in ((PLAIN, 51), (MISSING, 52)):
        row = _parsed(_job(question, d), dict(sql="SELECT 0"))
        assert row["kind"] == "invalid" and row["attempted"] is True and row["sql"] is None
        assert not {"selected", "typed", "mode", "draft_sha"}.intersection(row)


@pytest.mark.parametrize("arm", peers.ARMS)
def test_hidden_answer_is_rejected_before_application_parsing(arm):
    job = dict(_job(), arm=arm)
    reply = payload(compact(_choice(_job())))
    reply["usage"] = {"result": "55"}
    row = dict(job=_sha(compact(job)), request=_sha(compact(run.native(_job()))), arm=arm, domain=51)
    run._parse(job, row, reply, None)
    run.confirmed(row, job)
    assert row["kind"] == "incomplete" and row["attempted"] and row["sql"] is None
    assert "selected" not in row


@pytest.mark.parametrize("arm", set(peers.ARMS) - {"native"})
def test_peer_refusal_is_checked_against_the_real_question(arm):
    job = dict(_job(MISSING, 52), arm=arm)
    reply = payload(compact(dict(missing="managers")))
    for name in ("managers", "editors"):
        row = dict(job=_sha(compact(job)), arm=arm, domain=52)
        run._parse(job, row, reply, dict(gap=[name]))
        run.confirmed(row, job)
        assert row["kind"] == ("gap" if name == "managers" else "invalid")
        with pytest.raises(ValueError):
            run.confirmed(dict(row, selected=dict(missing="managers")), job)


def test_skip_has_no_proposal():
    row = _parsed(_job(), dict(skip=True))
    assert row["kind"] == "blocked" and row["attempted"] is False
    assert not {"selected", "typed", "selection_sha", "mode"}.intersection(row)


@pytest.mark.parametrize(("question", "d"), [(QUALIFIED, 51), (OUTSIDE, 53)])
def test_unexpressible_request_preserves_a_position_and_counts_as_a_failure(question, d):
    job = _job(question, d)
    body = run.native(job)
    assert job["question"] in body["messages"][-1]["content"]
    assert [set(o["properties"]) for o in body["response_schema"]["oneOf"]] == [{"skip"}]
    row = _parsed(job, dict(skip=True))
    assert row["kind"] == "blocked" and not row["attempted"] and row["sql"] is None
    for message in (dict(sql="SELECT 0"), dict(choice="0" * 16)):
        rejected = _parsed(job, message)
        assert rejected["kind"] == "invalid" and rejected["attempted"] and rejected["sql"] is None
    named = _parsed(job, dict(missing="mesa"))
    assert named["kind"] == "invalid" and named["missing"] == []


def test_place_outside_the_release_admits_nothing_even_from_a_forged_record():
    job = _job(OUTSIDE, 53)
    assert compose_scope.foreign_place(OUTSIDE, binding(53)) == "Mesa"
    row = _parsed(job, dict(skip=True))
    forged = dict(missing="mesa")
    changed = dict(row, kind="gap", missing=["mesa"], selected=forged, selection_sha=_sha(compact(forged)))
    with pytest.raises(ValueError):
        run.confirmed(changed, job)


@pytest.mark.parametrize("question", WHOLE)
def test_whole_of_the_released_places_is_not_a_place_outside_the_release(question):
    release = binding(53)
    assert compose_scope.foreign_place(question, release) in ("whole", "entire")
    assert not run.outside(question, release) and run.outside(OUTSIDE, release)
    job = _job(question, 53)
    body = run.native(job)
    assert [set(o["properties"]) for o in body["response_schema"]["oneOf"]] == [{"choice"}, {"skip"}]
    row = _parsed(job, _choice(job))
    assert row["kind"] == "sql" and row["attempted"] and row["sql"] == widened(row["typed"], release)
    skipped = _parsed(job, dict(skip=True))
    assert skipped["kind"] == "blocked" and not skipped["attempted"]
    assert run.preflight([job]) == dict(positions=1, replies=2, open=0, oversized=0, failures=0)


def test_preflight_binds_every_listed_reply_without_a_model():
    jobs = [_job(), _job(MISSING, 52), _job(QUALIFIED), dict(_job(COMPOSED), repeat=True)]
    jobs.append(dict(_job(), arm="langchain"))
    assert run.preflight(jobs) == dict(positions=3, replies=5, open=0, oversized=0, failures=0)


def test_preflight_lists_every_finite_branch_and_counts_the_open_ones():
    # The request of the path behind the candidate path holds a branch of two listed keys, one of
    # them an object. The candidate path withholds that branch and offers the skip alone.
    body = span_path.request(OPEN, binding(53))
    replies, unbounded, oversized = run._bounded(body)
    assert (unbounded, oversized) == (0, 0) and dict(skip=True) in replies
    nested = [r for r in replies if set(r) == {"report", "roles"}]
    assert len(nested) == 8 and all(type(r["roles"]) is dict for r in nested)
    assert len(replies) == 9
    job = _job(OPEN, 53)
    assert run._bounded(run.native(job)) == ([dict(skip=True)], 0, 0)
    assert run.preflight([job]) == dict(positions=1, replies=1, open=0, oversized=0, failures=0)
    for reply in nested:
        row = _parsed(job, reply)
        verdict = path.decide(OPEN, payload(compact(reply)), binding(53))
        assert (verdict.kind, verdict.sql, verdict.attempted) == ("invalid", None, True)
        assert (row["kind"], row["sql"], row["attempted"]) == ("invalid", None, True)
        assert path.program(OPEN, payload(compact(reply)), binding(53)) is None
    text = dict(type="object", additionalProperties=False, required=["missing"])
    free = dict(text, properties=dict(missing=dict(type="string")))
    schema = dict(oneOf=[free, body["response_schema"]["oneOf"][-1]])
    assert run._bounded(dict(response_schema=schema)) == ([dict(skip=True)], 1, 0)
    listed = dict(a=dict(enum=list(range(30))), b=dict(enum=list(range(30))))
    wide: dict[str, object] = dict(type="object", additionalProperties=False, required=["a", "b"])
    wide["properties"] = listed
    assert run._bounded(dict(response_schema=dict(oneOf=[wide]))) == ([], 0, 1)
    optional = dict(wide, required=["a"])
    assert run._bounded(dict(response_schema=dict(oneOf=[optional]))) == ([], 1, 0)


def test_preflight_names_only_the_position_of_a_reply_it_cannot_bind(monkeypatch):
    jobs = [dict(_job(), arm="langchain"), _job(), _job(MISSING, 52)]

    def broken(row, job):
        if job["domain"] == 52 and row["kind"] == "gap":
            raise ValueError("unbound")

    monkeypatch.setattr(run, "confirmed", broken)
    with pytest.raises(ValueError) as failure:
        run.preflight(jobs)
    message = str(failure.value)
    assert message.endswith("at positions [2]") and '"failures":1' in message
    assert MISSING not in message and "managers" not in message and "gap" not in message


def test_history_adds_the_first_multistage_bank_to_every_earlier_question():
    known = inputs.history()
    first = json.loads((pipeline_inputs.ROOT / "questions.json").read_text(encoding="utf-8"))
    assert len(first) == 15 and {q["question"] for q in first} <= known
    assert pipeline_inputs.history() < known and len(known) == len(pipeline_inputs.history()) + 15
    bank = [dict(q) for q in first]
    with pytest.raises(ValueError):
        schedule(bank, known)
    spaced = [dict(q, question="  ".join(q["question"].upper().split())) for q in first]
    with pytest.raises(ValueError):
        schedule(spaced, known)
    assert len(schedule(bank, pipeline_inputs.history())) == 90


def test_closure_reaches_every_source_of_the_candidate_path():
    files = {p.relative_to(inputs.BASE).as_posix() for p in inputs.closure()}
    for name in (
        "trial/span_evidence_choice_path.py",
        "trial/span_evidence_operator_choice.py",
        "trial/span_evidence_path.py",
        "trial/span_path.py",
        "trial/span_staged_plan.py",
        "trial/stage_path.py",
        "trial/synth_path.py",
        "trial/candidate_adapter.py",
        "trial/relation_path.py",
        "ontaix_engine/__init__.py",
        "ontaix_engine/analytics/scoped_draft.py",
        "ontaix_engine/analytics/related.py",
    ):
        assert "packages/engine/" + name in files
    assert all(f.startswith("packages/engine/") and f.endswith(".py") for f in files)
    assert not any("/pipeline_" in f or "/tests/" in f for f in files)


def test_missing_authored_module_stops_the_study(monkeypatch):
    monkeypatch.setattr(inputs, "find_spec", lambda _: None)
    for name in inputs.AUTHORED:
        with pytest.raises(ValueError, match="Missing authored module"):
            inputs.authored(name)
    with pytest.raises(ValueError):
        inputs.authored("trial.pipeline_python")
    with pytest.raises(ValueError, match="Missing authored module"):
        inputs.population(51, 8)
    with pytest.raises(ValueError, match="Missing authored module"):
        inputs.values()
    assert inputs.population(51, 0) == inputs.pipeline_six_population.population(51, 0)


def test_closure_stops_on_an_import_that_does_not_resolve_in_this_checkout(monkeypatch):
    real = inputs._source

    def lost(folder, module):
        return None if module == "trial.synth_path" else real(folder, module)

    monkeypatch.setattr(inputs, "_source", lost)
    with pytest.raises(ValueError):
        inputs.closure()


GOOD = """
from collections import Counter
from datetime import date


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    return sum(Counter(row[3] for row in visible[-1]).values()) + date(2024, 1, 1).year * 0
"""
LITE = """
import sqlite3
from contextlib import closing


def answer(domain: int, index: int, visible: tuple[list[tuple], ...]) -> int:
    with closing(sqlite3.connect(":memory:")) as db:
        return db.execute("SELECT 1").fetchone()[0]
"""


def test_authored_source_is_accepted_only_when_independent():
    inputs.independent(GOOD, database=False)
    inputs.independent(LITE, database=True)
    with pytest.raises(ValueError):
        inputs.independent(LITE, database=False)
    for line in (
        "from trial.portable_fixtures import binding",
        "import trial.typed_reference",
        "from ontaix_engine.analytics import related",
        "import os",
        "from pathlib import Path",
        "import socket",
        "import urllib.request",
        "import subprocess",
        "import importlib",
        "import sqlglot",
        "from . import pipeline_six_python",
        "from collections import *",
        "from datetime import date as d",
        "DATA = open('rows.txt').read()",
        "DATA = __import__('os')",
        "DATA = eval('1')",
        "DATA = (1).__class__",
        "DATA = getattr(Counter, 'x', None)",
    ):
        with pytest.raises(ValueError):
            inputs.independent(GOOD + line + "\n", database=False)
    for line in (
        "DB = sqlite3.connect('rows.db')",
        "DB = sqlite3.connect(':memory:', uri=True)",
        "DB = sqlite3.connect(database=':memory:')",
        "OPEN = sqlite3.connect",
        "SQL = 'ATTACH DATABASE \\'rows.db\\' AS other'",
        "DB = sqlite3.connect(':memory:').load_extension('x')",
        "import os",
    ):
        with pytest.raises(ValueError):
            inputs.independent(LITE + line + "\n", database=True)
