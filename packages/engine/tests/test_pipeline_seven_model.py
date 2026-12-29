"""The model calls of the hosted comparison: markers, the three calls, the spending cap, the token."""

import base64
import http.client
import io
import json
import time
import urllib.error
from email.message import Message

import pytest

from trial import pipeline_seven_model as hosted
from trial.span_draft_model import DEPLOYMENT, ENDPOINT

JOB = dict(arm="native", domain=51, index=0, question="How many dye treatments were Fixed?")


def _token(seconds, mark="a"):
    """A text of the shape of a bearer token that ends `seconds` from now. It opens nothing."""
    claims = json.dumps(dict(exp=int(time.time()) + seconds, mark=mark)).encode()
    return "eyJ-not-a-real-token." + base64.urlsafe_b64encode(claims).decode().rstrip("=") + ".0123456789"


SECRET = _token(3600)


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


def _signed_in(monkeypatch, outcomes, tokens=None):
    """A command line that gives SECRET as the token, or `tokens` in turn, and a deployment
    that plays `outcomes`."""
    calls: dict[str, list] = dict(token=[], sent=[])

    class Done:
        returncode = 0

        def __init__(self, text):
            self.stdout = text + "\n"

    def run(cmd, **kwargs):
        calls["token"].append(cmd)
        assert cmd[:3] == ["az.cmd", "account", "get-access-token"] and "--resource" in cmd
        return Done(tokens.pop(0) if tokens else SECRET)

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
    with pytest.raises(hosted.Halted) as stop:
        hosted.Hosted()(_request())
    assert str(stop.value) == "no_access_token" and not calls["sent"]


@pytest.mark.parametrize("code", [401, 403, 429, 500, 502, 503])
def test_a_fault_the_next_request_would_meet_too_halts(monkeypatch, code):
    refused = urllib.error.HTTPError(ENDPOINT, code, "refused", Message(), io.BytesIO(b""))
    _signed_in(monkeypatch, [refused])
    with pytest.raises(hosted.Halted) as stop:
        hosted.Hosted()(_request())
    assert str(stop.value) == f"http_{code}"


@pytest.mark.parametrize("code", [400, 404, 422])
def test_a_refusal_of_one_request_does_not_halt(monkeypatch, code):
    refused = urllib.error.HTTPError(ENDPOINT, code, "refused", Message(), io.BytesIO(b""))
    _signed_in(monkeypatch, [refused])
    with pytest.raises(hosted.Unanswered) as stop:
        hosted.Hosted()(_request())
    assert str(stop.value) == f"http_{code}" and not isinstance(stop.value, hosted.Halted)


def test_a_reply_that_breaks_off_or_a_deployment_out_of_reach_halts(monkeypatch):
    broken = http.client.IncompleteRead(b"{", 100)
    _signed_in(monkeypatch, [broken, urllib.error.URLError("down"), TimeoutError()])
    send = hosted.Hosted()
    for name in ("broken_reply", "unreachable", "unreachable"):
        with pytest.raises(hosted.Halted) as stop:
            send(_request())
        assert str(stop.value) == name


def test_a_reply_that_is_no_json_object_belongs_to_its_request(monkeypatch):
    calls = _signed_in(monkeypatch, [])
    monkeypatch.setattr(hosted.urllib.request, "urlopen", lambda call, timeout: io.BytesIO(b"[1]"))
    with pytest.raises(hosted.Unanswered) as stop:
        hosted.Hosted()(_request())
    assert str(stop.value) == "unreadable" and not isinstance(stop.value, hosted.Halted)
    assert len(calls["token"]) == 1


def test_a_position_remembers_a_halt_and_saves_it_as_its_error(tmp_path):
    def send(request):
        raise hosted.Halted("http_503")

    position = hosted.Position(tmp_path, 0, JOB, send, hosted.Ledger(1.0))
    position.open()
    assert position(_request()) is None and position.halted == "http_503"
    position.close()
    saved = hosted.exchanges(tmp_path, 0, JOB)
    assert saved["finished"] and saved["calls"][0]["error"] == "http_503"

    def refused(request):
        raise hosted.Unanswered("http_400")

    other = hosted.Position(tmp_path, 1, JOB, refused, hosted.Ledger(1.0))
    other.open()
    assert other(_request()) is None and other.halted is None and other.error == "http_400"


def test_the_token_is_taken_before_a_position_and_sends_nothing(monkeypatch):
    calls = _signed_in(monkeypatch, [])
    send = hosted.Hosted()
    hosted.ready(send)
    hosted.ready(send)
    assert len(calls["token"]) == 1 and not calls["sent"]
    # A model that has nothing to prepare is ready.
    hosted.ready(lambda request: _reply())


def test_no_token_halts_before_any_request(monkeypatch):
    calls = _signed_in(monkeypatch, [])

    class Failed:
        returncode = 1
        stdout = ""

    monkeypatch.setattr(hosted.subprocess, "run", lambda cmd, **kwargs: Failed())
    with pytest.raises(hosted.Halted) as stop:
        hosted.ready(hosted.Hosted())
    assert str(stop.value) == "no_access_token" and not calls["sent"]

    def absent(cmd, **kwargs):
        raise FileNotFoundError("az.cmd")

    monkeypatch.setattr(hosted.subprocess, "run", absent)
    with pytest.raises(hosted.Halted):
        hosted.ready(hosted.Hosted())


def test_a_token_is_replaced_by_its_own_expiry(monkeypatch):
    first, second = _token(hosted.TOKEN_MARGIN + 300, "first"), _token(7200, "second")
    calls = _signed_in(monkeypatch, [_reply("one"), _reply("two")], [first, second])
    send = hosted.Hosted()
    send(_request("a"))
    assert len(calls["token"]) == 1
    # 400 seconds later the first token has less than the margin left, long before any fixed age.
    now = time.time()
    monkeypatch.setattr(hosted.time, "time", lambda: now + 400)
    send(_request("b"))
    assert len(calls["token"]) == 2
    assert calls["sent"][0].get_header("Authorization") == "Bearer " + first
    assert calls["sent"][1].get_header("Authorization") == "Bearer " + second


@pytest.mark.parametrize("text", ["opaque-text", "a.b.c", _token(hosted.TOKEN_MARGIN - 60), ""])
def test_a_token_that_states_no_expiry_or_ends_too_soon_is_no_token(monkeypatch, text):
    calls = _signed_in(monkeypatch, [_reply()], [text])
    with pytest.raises(hosted.Halted) as stop:
        hosted.Hosted()(_request())
    assert str(stop.value) == "no_access_token" and not calls["sent"]
    assert text not in repr(stop.value) or not text


def test_the_capture_files_are_bound_and_a_change_is_seen(tmp_path):
    hosted._save(tmp_path / "requests.json", dict(order=[]))
    position = hosted.Position(tmp_path, 0, JOB, lambda request: _reply("one"), hosted.Ledger(1.0))
    position.open()
    position(_request("a"))
    position.close()
    first = hosted.bind(tmp_path)
    listed = json.loads((tmp_path / hosted.BOUND).read_text(encoding="utf-8"))
    assert set(listed) == {"requests.json", "000.sent", "000-0.sent", "000-0.json", "000.json"}
    assert hosted.bound(tmp_path) == first
    # A later position is added to the record; what was recorded stays as it was.
    other = hosted.Position(tmp_path, 1, JOB, lambda request: _reply("two"), hosted.Ledger(1.0))
    other.open()
    other(_request("b"))
    with pytest.raises(ValueError):
        hosted.bound(tmp_path)
    other.close()
    second = hosted.bind(tmp_path)
    assert second != first and hosted.bound(tmp_path) == second
    # A file that is no capture is no part of the record.
    (tmp_path / "decisions.jsonl").write_text("{}\n", encoding="utf-8")
    assert hosted.bound(tmp_path) == second


@pytest.mark.parametrize("name", ["000-0.json", "000.json", "000.sent", "requests.json"])
def test_a_saved_file_that_was_changed_removed_or_added_breaks_the_binding(tmp_path, name):
    hosted._save(tmp_path / "requests.json", dict(order=[]))
    position = hosted.Position(tmp_path, 0, JOB, lambda request: _reply("one"), hosted.Ledger(1.0))
    position.open()
    position(_request("a"))
    position.close()
    hosted.bind(tmp_path)
    file = tmp_path / name
    kept = file.read_bytes()
    file.write_bytes(kept.replace(b"}", b" }", 1))
    with pytest.raises(ValueError):
        hosted.bound(tmp_path)
    with pytest.raises(ValueError):
        hosted.bind(tmp_path)
    file.unlink()
    with pytest.raises(ValueError):
        hosted.bound(tmp_path)
    file.write_bytes(kept)
    assert hosted.bound(tmp_path)
    (tmp_path / "001.sent").write_text("{}", encoding="utf-8")
    with pytest.raises(ValueError):
        hosted.bound(tmp_path)
