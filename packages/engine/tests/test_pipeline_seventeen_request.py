"""The request the native route of the thirteenth comparison drafts under: the registration states
"algebra", the harness route must build that request, and generate sends nothing otherwise.

The first test fails on a revision whose route drafts under another request by default; it passes
once the candidate whose route drafts under "algebra" is merged."""

from typing import get_args

import pytest

from trial import pipeline_seven_model as hosted
from trial import pipeline_seventeen_bound, span_draft_prompt
from trial import pipeline_seventeen_study as study
from trial.pipeline_seventeen_fixtures import DOMAINS, binding

seven = pipeline_seventeen_bound.module("pipeline_seven")
QUESTION = "How many bell peals were Abandoned?"


def _job(domain: int = 81, question: str = QUESTION) -> dict:
    return dict(arm="native", domain=domain, index=0, id="probe", question=question, repeat=False, skip=None)


def test_the_registered_request_is_algebra():
    assert study.NATIVE_REQUEST == "algebra"


@pytest.mark.parametrize("domain", DOMAINS)
def test_the_native_route_of_the_harness_drafts_under_the_registered_request(domain):
    built = seven.first_request(_job(domain), None)
    release = binding(domain)
    algebra = span_draft_prompt.draft(QUESTION, release, "none", "algebra")
    periods = span_draft_prompt.draft(QUESTION, release, "none", "periods")
    assert built["messages"][0]["role"] == "system"
    assert built["messages"][0]["content"] == algebra["messages"][0]["content"]
    assert built["messages"][0]["content"] != periods["messages"][0]["content"]
    assert built == algebra
    found = study.drafted_under(_job(domain))
    assert "algebra" in found and "periods" not in found
    study.require_native_request([_job(domain)])


def test_generate_sends_nothing_when_the_route_drafts_under_another_request(tmp_path, monkeypatch):
    found = study.drafted_under(_job())
    other = next(name for name in get_args(span_draft_prompt.Naming) if name not in found)
    monkeypatch.setattr(study, "NATIVE_REQUEST", other)
    monkeypatch.setattr(study, "locked", lambda: ([_job()], dict(jobs="x", order=[])))
    called = []
    monkeypatch.setattr(seven, "generate", lambda *args: called.append(args) or 0)
    sent = []
    with pytest.raises(ValueError, match="The native route drafts under"):
        study.generate(tmp_path, {}, lambda request: sent.append(request) or {}, hosted.Ledger(1.0))
    assert called == [] and sent == [] and list(tmp_path.iterdir()) == []


def test_a_route_that_drafts_under_periods_is_refused_whatever_is_registered(monkeypatch):
    found = study.drafted_under(_job())
    monkeypatch.setattr(study, "drafted_under", lambda job: (*found, study.NATIVE_REQUEST, "periods"))
    with pytest.raises(ValueError, match="The native route drafts under"):
        study.require_native_request([_job()])


def test_the_check_needs_a_native_position():
    with pytest.raises(ValueError):
        study.require_native_request([dict(_job(), arm="haystack")])


@pytest.mark.parametrize("domain", DOMAINS)
def test_the_native_statement_of_a_plain_count_passes_the_admission_screen(domain):
    # Fails on a candidate whose statements the comparison's shared screen refuses.
    assert study.screened(domain) is None
    study.require_native_screen()


def test_generate_sends_nothing_when_the_screen_refuses_the_native_statement(tmp_path, monkeypatch):
    monkeypatch.setattr(study, "locked", lambda: ([_job()], dict(jobs="x", order=[])))
    monkeypatch.setattr(study, "require_native_request", lambda jobs: None)
    monkeypatch.setattr(study, "screened", lambda domain: "result")
    called = []
    monkeypatch.setattr(seven, "generate", lambda *args: called.append(args) or 0)
    with pytest.raises(ValueError, match="The admission screen refuses"):
        study.generate(tmp_path, {}, lambda request: {}, hosted.Ledger(1.0))
    assert called == [] and list(tmp_path.iterdir()) == []
