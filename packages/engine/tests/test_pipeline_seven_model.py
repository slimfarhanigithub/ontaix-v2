"""The model calls of the hosted comparison: markers, the three calls, the spending cap, the token."""

import io
import json
import urllib.error
from email.message import Message

import pytest

from trial import pipeline_seven_model as hosted
from trial.span_draft_model import DEPLOYMENT, ENDPOINT

JOB = dict(arm="native", domain=51, index=0, question="How many dye treatments were Fixed?")
SECRET = "eyJ-not-a-real-token-0123456789"


def _reply(text="SELECT 1", tokens=(1000, 20), finish="stop"):
    return dict(
        choices=[dict(message=dict(role="assistant", content=text), finish_reason=finish)],
        usage=dict(prompt_tokens=tokens[0], completion_tokens=tokens[1]),
    )


def _request(text="first"):
    return hosted.body([dict(role="user", content=text)])


def test_the_common_conditions_of_a_request():
    request = _request()
    assert request["model"] == DEPLOYMENT and request["reasoning_effort"] == "none"
    assert request["max_completion_tokens"] == hosted.TOKENS == 1600
    assert hosted.conforms(request)
    assert hosted.conforms(dict(request, max_completion_tokens=400, response_format={"type": "json_object"}))
    for changed in (
        dict(request, model="another"),
        dict(request, reasoning_effort="low"),
        dict(request, max_completion_tokens=hosted.TOKENS + 1),
        dict(request, tools=[]),
        dict(request, temperature=0),
        dict(request, messages=[]),
        dict(request, messages=[dict(role="tool", content="rows")]),
        dict(request, messages=[dict(role="user", content="q", name="x")]),
    ):
        assert not hosted.conforms(changed)


def test_the_marker_is_written_before_the_request_and_the_reply_after(tmp_path):
    seen = []

    def send(request):
        seen.append(sorted(p.name for p in tmp_path.iterdir()))
        return _reply()

    position = hosted.Position(tmp_path, 0, JOB, send, hosted.Ledger(1.0))
    position.open()
    assert position(_request()) == _reply()
    position.close()
    assert seen == [["000-0.sent", "000.sent"]]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["000-0.json", "000-0.sent", "000.json", "000.sent"]
    saved = hosted.exchanges(tmp_path, 0, JOB)
    assert saved["finished"] and [c["reply"] for c in saved["calls"]] == [_reply()]
    assert saved["calls"][0]["elapsed_ns"] > 0 and saved["calls"][0]["error"] is None


def test_a_position_makes_three_calls_and_no_more(tmp_path):
    sent = []

    def send(request):
        sent.append(request)
        return _reply()

    position = hosted.Position(tmp_path, 4, JOB, send, hosted.Ledger(1.0))
    position.open()
    replies = [position(_request(str(n))) for n in range(5)]
    position.close()
    assert [r is not None for r in replies] == [True, True, True, False, False]
    assert len(sent) == hosted.CALLS == 3 and position.error == "calls_exhausted"
    assert len(hosted.exchanges(tmp_path, 4, JOB)["calls"]) == 3


def test_a_request_without_a_reply_is_kept_and_never_sent_again(tmp_path):
    sent = []

    def send(request):
        sent.append(request)
        raise hosted.Unanswered("http_429")

    position = hosted.Position(tmp_path, 0, JOB, send, hosted.Ledger(1.0))
    position.open()
    assert position(_request()) is None
    position.close()
    assert len(sent) == 1 and position.error == "http_429"
    (call,) = hosted.exchanges(tmp_path, 0, JOB)["calls"]
    assert call["reply"] is None and call["error"] == "http_429"
    with pytest.raises(FileExistsError):
        hosted.Position(tmp_path, 0, JOB, send, hosted.Ledger(1.0)).open()
    assert len(sent) == 1


def test_an_interrupted_position_is_lost_and_stays_started(tmp_path):
    def send(request):
        raise KeyboardInterrupt

    position = hosted.Position(tmp_path, 0, JOB, send, hosted.Ledger(1.0))
    position.open()
    with pytest.raises(KeyboardInterrupt):
        position(_request())
    saved = hosted.exchanges(tmp_path, 0, JOB)
    assert not saved["finished"]
    assert [(c["error"], c["reply"], c["elapsed_ns"]) for c in saved["calls"]] == [
        ("lost_in_flight", None, None)
    ]
    assert hosted.started(tmp_path) == 1


def test_started_positions_are_the_first_ones_without_a_gap(tmp_path):
    for index in (0, 1):
        position = hosted.Position(tmp_path, index, JOB, lambda request: _reply(), hosted.Ledger(1.0))
        position.open()
        position.close()
    assert hosted.started(tmp_path) == 2
    hosted.Position(tmp_path, 3, JOB, lambda request: _reply(), hosted.Ledger(1.0)).open()
    with pytest.raises(ValueError):
        hosted.started(tmp_path)


def test_spending_is_computed_from_the_token_counts(tmp_path):
    ledger = hosted.Ledger(100.0)
    ledger.add(_reply(tokens=(1_000_000, 0)))
    assert ledger.spent == pytest.approx(2.19)
    ledger.add(_reply(tokens=(0, 1_000_000)))
    assert ledger.spent == pytest.approx(2.19 + 10.94)
    assert hosted.reserve() == pytest.approx(3 * (16_000 * 2.19 + 1600 * 10.94) / 1_000_000)
    assert hosted.usage(_reply(tokens=(7, 9))) == (7, 9) and hosted.usage(dict(usage=None)) == (0, 0)


def test_the_cap_stops_a_position_before_its_marker(tmp_path):
    sent = []

    def send(request):
        sent.append(request)
        return _reply()

    ledger = hosted.Ledger(0.20)
    ledger.add(_reply(tokens=(40_000, 0)))
    position = hosted.Position(tmp_path, 0, JOB, send, ledger)
    with pytest.raises(hosted.BudgetReached):
        position.open()
    assert not sent and not list(tmp_path.iterdir())


def test_the_cap_stops_a_call_before_its_marker(tmp_path):
    sent = []

    def send(request):
        sent.append(request)
        return _reply(tokens=(0, 100_000))

    ledger = hosted.Ledger(1.0)
    position = hosted.Position(tmp_path, 0, JOB, send, ledger)
    position.open()
    position(_request("one"))
    assert ledger.spent == pytest.approx(1.094)
    with pytest.raises(hosted.BudgetReached):
        position(_request("two"))
    assert len(sent) == 1 and not (tmp_path / "000-1.sent").exists()


def test_a_ledger_counts_what_earlier_folders_hold(tmp_path):
    first, second = tmp_path / "a", tmp_path / "b"
    for folder in (first, second):
        folder.mkdir()
        position = hosted.Position(
            folder, 0, JOB, lambda request: _reply(tokens=(100_000, 0)), hosted.Ledger(1.0)
        )
        position.open()
        position(_request())
        position.close()
    assert hosted.Ledger(1.0, (tmp_path,)).spent == pytest.approx(2 * 0.219)
    assert hosted.Ledger(1.0, (tmp_path / "missing",)).spent == 0


def test_saved_calls_are_served_only_for_the_requests_that_were_sent(tmp_path):
    position = hosted.Position(tmp_path, 0, JOB, lambda request: _reply(), hosted.Ledger(1.0))
    position.open()
    for text in ("one", "two"):
        position(_request(text))
    position.close()
    calls = hosted.exchanges(tmp_path, 0, JOB)["calls"]
    ordered = hosted.Saved(calls, ordered=True)
    assert ordered(_request("one")) == _reply() and ordered.served == {0}
    with pytest.raises(hosted.Changed):
        ordered(_request("one"))
    free = hosted.Saved(calls, ordered=False)
    assert free(_request("two")) == _reply() and free(_request("two")) == _reply() and free.served == {1}
    with pytest.raises(hosted.Changed):
        free(_request("three"))


def test_a_reply_is_a_text_only_when_it_is_one_finished_choice():
    assert hosted.content(_reply("x")) == "x"
    assert hosted.content(_reply("x", finish="length")) is None
    assert hosted.content(dict(choices=[])) is None and hosted.content(None) is None
    choice = dict(message=dict(role="assistant", content="x"), finish_reason="stop")
    assert hosted.content(dict(choices=[choice, choice])) is None


def _signed_in(monkeypatch, outcomes):
    """A command line that gives SECRET as the token, and a deployment that plays `outcomes`."""
    calls: dict[str, list] = dict(token=[], sent=[])

    class Done:
        returncode = 0
        stdout = SECRET + "\n"

    def run(cmd, **kwargs):
        calls["token"].append(cmd)
        assert cmd[:3] == ["az.cmd", "account", "get-access-token"] and "--resource" in cmd
        return Done()

    def urlopen(call, timeout):
        calls["sent"].append(call)
        outcome = outcomes.pop(0)
        if isinstance(outcome, Exception):
            raise outcome
        return io.BytesIO(json.dumps(outcome).encode())

    monkeypatch.setattr(hosted.subprocess, "run", run)
    monkeypatch.setattr(hosted.urllib.request, "urlopen", urlopen)
    return calls


def test_the_deployment_is_reached_with_the_token_of_the_command_line_and_nothing_else(monkeypatch, tmp_path):
    calls = _signed_in(monkeypatch, [_reply("one"), _reply("two")])
    send = hosted.Hosted()
    position = hosted.Position(tmp_path, 0, JOB, send, hosted.Ledger(1.0))
    position.open()
    assert hosted.content(position(_request("a"))) == "one"
    assert hosted.content(position(_request("b"))) == "two"
    position.close()
    first = calls["sent"][0]
    assert first.full_url == ENDPOINT and first.get_method() == "POST"
    assert first.get_header("Authorization") == "Bearer " + SECRET
    assert "api-key" not in {name.lower() for name in first.headers}
    assert json.loads(first.data) == _request("a")
    assert len(calls["token"]) == 1
    for file in tmp_path.iterdir():
        assert SECRET not in file.read_text(encoding="utf-8")
    assert SECRET not in repr(vars(position)) and SECRET not in repr(position.ledger.__dict__)


def test_a_refused_request_is_one_attempt_and_names_no_secret(monkeypatch):
    body = io.BytesIO(b"slow down " + SECRET.encode())
    refused = urllib.error.HTTPError(ENDPOINT, 429, "Too many", Message(), body)
    calls = _signed_in(monkeypatch, [refused, urllib.error.URLError("down")])
    send = hosted.Hosted()
    with pytest.raises(hosted.Unanswered) as stop:
        send(_request())
    assert str(stop.value) == "http_429" and SECRET not in repr(stop.value)
    with pytest.raises(hosted.Unanswered) as stop:
        send(_request())
    assert str(stop.value) == "unreachable"
    assert len(calls["sent"]) == 2


def test_no_token_is_no_request(monkeypatch):
    calls = _signed_in(monkeypatch, [])

    class Failed:
        returncode = 1
        stdout = ""

    monkeypatch.setattr(hosted.subprocess, "run", lambda cmd, **kwargs: Failed())
    with pytest.raises(hosted.Unanswered) as stop:
        hosted.Hosted()(_request())
    assert str(stop.value) == "no_access_token" and not calls["sent"]
