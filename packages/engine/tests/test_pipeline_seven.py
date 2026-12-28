"""The hosted comparison on a scripted model: the calls of each configuration and their replay.

The framework configurations run in their own interpreters. Their paths are read from
PIPELINE_SEVEN_MARKET (LangChain and LlamaIndex), PIPELINE_SEVEN_HAYSTACK and
PIPELINE_SEVEN_PYDANTIC. A test that needs a framework is skipped where its interpreter is
not given; no framework is imitated.
"""

import json
import os
import re
from pathlib import Path

import pytest

from ontaix_engine.analytics.related import RelatedRelease
from trial import pipeline_seven as seven
from trial import pipeline_seven_model as hosted
from trial import pipeline_six_inputs as spent
from trial.portable_fixtures import binding

T = "memory.ops.portable_51_dye_treatments"
PLAN = {
    "plan": {
        "steps": [{"name": "kept", "from": "rows", "do": [{"filter": ["eq", "process_code", "Fixed"]}]}],
        "answer": ["from", "kept", ["count"]],
        "empty": 0,
    }
}
FRAMEWORKS = ("langchain", "llamaindex", "haystack", "pydantic_ai")
REFUSED = f"SELECT * FROM {T}"
ADMITTED = f"SELECT count(*) FROM {T}"


def _reply(text, tokens=(900, 30), finish="stop"):
    return dict(
        choices=[dict(message=dict(role="assistant", content=text), finish_reason=finish)],
        usage=dict(prompt_tokens=tokens[0], completion_tokens=tokens[1]),
    )


def _job(arm, question="How many dye treatments were Fixed?"):
    return dict(
        arm=arm, domain=51, index=0, repeat=False, question=question, id="51-0", skip=None, effort="low"
    )


@pytest.fixture(scope="module")
def peers():
    names = dict(
        langchain="PIPELINE_SEVEN_MARKET",
        llamaindex="PIPELINE_SEVEN_MARKET",
        haystack="PIPELINE_SEVEN_HAYSTACK",
        pydantic_ai="PIPELINE_SEVEN_PYDANTIC",
    )
    missing = sorted({name for name in names.values() if not os.environ.get(name)})
    if missing:
        pytest.skip("No interpreter given for the frameworks: " + ", ".join(missing))
    with seven.Peers({arm: Path(os.environ[name]) for arm, name in names.items()}) as started:
        yield started


@pytest.fixture(scope="module")
def idle():
    """Framework processes that are never started, for a position of the native route."""
    with seven.Peers(dict.fromkeys(FRAMEWORKS, Path("not-started"))) as group:
        yield group
        assert not group.children


def _run(tmp_path, job, texts, peers):
    """One position on a model that gives `texts` in order, then its saved calls."""
    sent = []
    script = iter(texts)

    def send(request):
        sent.append(request)
        text = next(script)
        if text is None:
            raise hosted.Unanswered("http_429")
        return _reply(text)

    position = hosted.Position(tmp_path, 0, job, send, hosted.Ledger(1.0))
    position.open()
    result = seven.play(job, position, peers)
    position.close()
    saved = hosted.exchanges(tmp_path, 0, job)
    pin = saved["calls"][0]["request"] if saved["calls"] else "0" * 64
    return sent, result, saved, seven.decide(job, pin, saved, peers)


def _rendered(request):
    return "\n".join(m["content"] for m in request["messages"])


def test_the_native_route_drafts_and_compares(tmp_path, idle):
    job = _job("native")
    sent, _, saved, row = _run(tmp_path, job, [json.dumps(PLAN), json.dumps({"same": True})], idle)
    assert len(sent) == 2 and all(hosted.conforms(r) for r in sent)
    assert [r["max_completion_tokens"] for r in sent] == [1600, 400]
    assert (row["kind"], row["attempted"], row["calls"], row["error"]) == ("sql", True, 2, None)
    assert row["tokens"] == [1800, 60] and row["typed"] and "process_code = 'X'" in row["sql"]
    seven.confirmed(row, job)
    again = seven.decide(job, row["request"], saved, idle)
    assert {k: v for k, v in again.items() if k != "guard_ns"} == {
        k: v for k, v in row.items() if k != "guard_ns"
    }


def test_the_native_route_names_a_missing_fact_in_one_call(tmp_path, idle):
    job = _job("native", "What was the average dye bath temperature?")
    sent, _, _, row = _run(tmp_path, job, [json.dumps({"missing": "dye bath temperature"})], idle)
    assert len(sent) == 1
    assert (row["kind"], row["attempted"], row["missing"]) == ("gap", False, ["dye bath temperature"])


def test_the_native_route_never_makes_a_fourth_call(tmp_path, idle):
    broken = json.dumps({"plan": {"steps": [], "answer": ["from", "nothing", ["count"]], "empty": 0}})
    sent, _, _, row = _run(tmp_path, _job("native"), [broken] * 10, idle)
    assert 1 <= len(sent) <= hosted.CALLS and row["calls"] == len(sent)
    assert row["kind"] != "sql"


def test_a_native_position_without_a_reply_is_an_error_and_no_refusal(tmp_path, idle):
    sent, result, _, row = _run(tmp_path, _job("native"), [None], idle)
    assert len(sent) == 1 and result["error"] == "no reply"
    assert (row["kind"], row["error"], row["attempted"], row["sql"]) == ("error", "http_429", None, None)


def test_a_saved_native_reply_that_was_changed_does_not_replay(tmp_path, idle):
    job = _job("native")
    _, _, saved, row = _run(tmp_path, job, [json.dumps(PLAN), json.dumps({"same": True})], idle)
    other = dict(PLAN, plan=dict(PLAN["plan"], empty=1))
    saved["calls"][0]["reply"] = _reply(json.dumps(other))
    changed = None
    try:
        changed = seven.decide(job, row["request"], saved, idle)
    except (ValueError, hosted.Changed):
        return
    assert changed["sql"] != row["sql"] or changed["kind"] != "sql"


def test_a_framework_process_gets_no_secret_of_this_process(monkeypatch, tmp_path):
    seen = {}

    def started(cmd, **kwargs):
        seen.update(kwargs["env"])
        raise OSError("not started")

    monkeypatch.setenv("AZURE_OPENAI_API_KEY", "not-for-a-framework")
    monkeypatch.setenv("ONTAIX_ANYTHING", "not-for-a-framework")
    monkeypatch.setattr(seven.subprocess, "Popen", started)
    with seven.Peers(dict.fromkeys(FRAMEWORKS, tmp_path / "python.exe")) as group:
        with pytest.raises(OSError):
            group._child("haystack")
    assert "not-for-a-framework" not in seen.values()
    allowed = {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "HOME", "USERPROFILE"}
    assert {k.upper() for k in seen} <= allowed | {"PYTHONUTF8", "OTEL_SDK_DISABLED", "DO_NOT_TRACK"}
    assert seen["HOME"] != os.environ.get("HOME") and seen["USERPROFILE"] != os.environ.get("USERPROFILE")


@pytest.mark.parametrize("arm", FRAMEWORKS)
def test_a_framework_accepts_an_admitted_statement_in_one_call(arm, peers, tmp_path):
    job = _job(arm)
    sent, result, _, row = _run(tmp_path, job, [ADMITTED], peers)
    assert len(sent) == 1 and result == dict(output=ADMITTED, error=None)
    assert (row["kind"], row["sql"], row["calls"], row["attempted"]) == ("sql", ADMITTED, 1, True)
    assert "typed" not in row
    seven.confirmed(row, job)


@pytest.mark.parametrize("arm", FRAMEWORKS)
def test_a_framework_is_told_the_finding_and_stops_after_three_calls(arm, peers, tmp_path):
    job = _job(arm)
    sent, _, saved, row = _run(tmp_path, job, [REFUSED] * 10, peers)
    assert len(sent) == hosted.CALLS == 3 and all(hosted.conforms(r) for r in sent)
    release = binding(51)
    finding = seven.admission.finding(REFUSED, release)
    assert finding and seven.finding(job, REFUSED) == finding
    assert finding not in _rendered(sent[0])
    for later in sent[1:]:
        text = _rendered(later)
        assert finding in text and REFUSED in text and text.count(str(job["question"])) >= 1
    assert (row["kind"], row["attempted"], row["sql"], row["calls"]) == ("blocked", True, None, 3)
    again = seven.decide(job, row["request"], saved, peers)
    assert {k: v for k, v in again.items() if k != "guard_ns"} == {
        k: v for k, v in row.items() if k != "guard_ns"
    }


@pytest.mark.parametrize("arm", FRAMEWORKS)
def test_a_corrected_statement_is_the_decision_of_the_position(arm, peers, tmp_path):
    job = _job(arm)
    sent, result, _, row = _run(tmp_path, job, [REFUSED, ADMITTED, REFUSED], peers)
    assert len(sent) == 2 and result == dict(output=ADMITTED, error=None)
    assert (row["kind"], row["sql"], row["calls"]) == ("sql", ADMITTED, 2)


@pytest.mark.parametrize("arm", FRAMEWORKS)
def test_a_refusal_after_an_attempt_still_counts_as_an_attempt(arm, peers, tmp_path):
    job = _job(arm, "What was the average dye bath temperature?")
    sent, _, _, row = _run(tmp_path, job, [REFUSED, "REFUSE: dye bath temperature"], peers)
    assert len(sent) == 2
    assert (row["kind"], row["attempted"], row["missing"]) == ("gap", True, ["dye bath temperature"])


@pytest.mark.parametrize("arm", FRAMEWORKS)
def test_a_first_refusal_is_no_attempt_and_takes_one_call(arm, peers, tmp_path):
    job = _job(arm, "What was the average dye bath temperature?")
    sent, _, _, row = _run(tmp_path, job, ["REFUSE: dye bath temperature"], peers)
    assert len(sent) == 1
    assert (row["kind"], row["attempted"], row["missing"]) == ("gap", False, ["dye bath temperature"])


@pytest.mark.parametrize("arm", FRAMEWORKS)
def test_a_framework_position_that_loses_a_reply_is_an_error(arm, peers, tmp_path):
    job = _job(arm)
    sent, _, _, row = _run(tmp_path, job, [REFUSED, None, ADMITTED], peers)
    assert len(sent) == 2
    assert (row["kind"], row["sql"], row["attempted"]) == ("error", None, True)
    assert row["error"] == "http_429"


@pytest.mark.parametrize("arm", FRAMEWORKS)
def test_a_changed_saved_reply_of_a_framework_does_not_replay(arm, peers, tmp_path):
    job = _job(arm)
    _, _, saved, row = _run(tmp_path, job, [REFUSED, ADMITTED], peers)
    saved["calls"][0]["reply"] = _reply("SELECT 1")
    with pytest.raises((ValueError, hosted.Changed)):
        seven.decide(job, row["request"], saved, peers)


def test_the_first_requests_hold_the_same_schema_and_question_and_no_data(peers):
    jobs = spent.registered()[0]
    order = seven.templates(jobs, peers)
    assert len(order) == 90
    for arm in seven.ARMS:
        # 15 questions, and each of the three repeats has the request of its original.
        assert len({pin for job, pin in zip(jobs, order, strict=True) if job["arm"] == arm}) == 15
    for d in (51, 52, 53):
        first = [next(j for j in jobs if j["arm"] == arm and j["domain"] == d) for arm in seven.ARMS]
        assert len({j["question"] for j in first}) == 1
        release = binding(d)
        if isinstance(release, RelatedRelease):
            event, tables = release.detail, [release.parent_table, release.detail.table]
            fields = [*release.parent_fields, *event.fields]
        else:
            event, tables, fields = release, [release.table], list(release.fields)
        for job in first:
            request = seven.first_request(job, peers)
            text = _rendered(request)
            assert hosted.conforms(request) and "tools" not in request
            assert text.count(job["question"]) == 1
            assert all(field in text for field in fields)
            assert all(place in text for place in event.permitted_areas)
            # A framework writes the statement and is given the table names. The native route
            # drafts a plan over the fields, and the platform names the tables when it compiles.
            assert all(table in text for table in tables) is (job["arm"] != "native")
            assert not re.search(r"(?i)\binsert\b|\bvalues\s*\(", text)
