"""The hosted comparison on a scripted model: the calls of each configuration and their replay.

The framework configurations run in their own interpreters. Their paths are read from
PIPELINE_SEVEN_MARKET (LangChain and LlamaIndex), PIPELINE_SEVEN_HAYSTACK and
PIPELINE_SEVEN_PYDANTIC. A test that needs a framework is skipped where its interpreter is
not given; no framework is imitated.
"""

import json
import os
import re
import subprocess
from pathlib import Path

import pytest

from ontaix_engine.analytics.related import RelatedRelease
from tests import span_draft_sets
from trial import pipeline_seven as seven
from trial import pipeline_seven_model as hosted
from trial import pipeline_seven_rehearsal as rehearsal
from trial import pipeline_seven_score as score
from trial import pipeline_six_inputs as spent
from trial import span_draft_model
from trial.portable_fixtures import binding
from trial.span_draft_path import CHOSEN
from trial.span_draft_path import Path as Route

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


def _cut(text):
    """A reply the deployment cut at the token cap."""
    return _reply(text, finish="length")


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
        return text if isinstance(text, dict) else _reply(text)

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


@pytest.mark.parametrize(
    "other",
    [
        json.dumps(dict(PLAN, plan=dict(PLAN["plan"], empty=1))),
        json.dumps({"missing": "dye bath temperature"}),
        "not a draft",
    ],
)
def test_a_saved_native_draft_that_was_changed_does_not_replay(tmp_path, idle, other):
    job = _job("native")
    _, _, saved, row = _run(tmp_path, job, [json.dumps(PLAN), json.dumps({"same": True})], idle)
    saved["calls"][0]["reply"] = _reply(other)
    # The later request of the position was built from the draft: another draft asks another.
    with pytest.raises((ValueError, hosted.Changed)):
        seven.decide(job, row["request"], saved, idle)


def test_a_changed_last_reply_is_caught_by_the_binding_of_the_files(tmp_path, idle):
    job = _job("native")
    hosted._save(tmp_path / "requests.json", dict(order=[]))
    _, _, _, row = _run(tmp_path, job, [json.dumps(PLAN), json.dumps({"same": True})], idle)
    hosted.bind(tmp_path)
    file = tmp_path / "000-1.json"
    record = json.loads(file.read_text(encoding="utf-8"))
    record["reply"] = _reply(json.dumps({"same": False}))
    file.write_text(json.dumps(record, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    # No later request depends on the last reply, so the replay alone decides it as it reads.
    changed = seven.decide(job, row["request"], hosted.exchanges(tmp_path, 0, job), idle)
    assert changed["kind"] != row["kind"] or changed["sql"] != row["sql"]
    # The digest recorded at dispatch is what refuses it.
    with pytest.raises(ValueError, match="capture files differ"):
        hosted.bound(tmp_path)


def test_the_native_route_is_never_served_from_the_development_replies(tmp_path, idle, monkeypatch):
    kept = span_draft_model.Saved()
    route = Route(lambda body: None, CHOSEN, repair=True)
    # A development question of one of the three businesses whose draft is saved under the
    # request the route builds for it.
    held = [
        dict(_job("native", case.question), domain=d, id=f"{d}-0")
        for cases in span_draft_sets.sets().values()
        for case in cases
        for d in (51, 52, 53)
        if span_draft_sets.RELEASES[case.release] is binding(d)
        and kept(route.request(case.question, binding(d))) is not None
    ]
    assert held, "No saved development reply answers a request the native route builds"
    job = held[0]
    request = route.request(job["question"], binding(job["domain"]))
    development = kept(request)
    assert development is not None and span_draft_model.text(development) != '{"missing": "weather"}'

    def never(self, body):
        raise AssertionError("The development replies were asked")

    monkeypatch.setattr(span_draft_model.Saved, "__call__", never)
    monkeypatch.setattr(span_draft_model.Live, "__call__", never)
    # The request has a saved development reply; the position still sends it and reads its own.
    sent, _, saved, row = _run(tmp_path, job, ['{"missing": "weather"}'], idle)
    assert sent == [request] and saved["calls"][0]["reply"] == _reply('{"missing": "weather"}')
    assert (row["kind"], row["calls"], row["missing"]) == ("gap", 1, ["weather"])
    again = seven.decide(job, row["request"], saved, idle)
    assert again["kind"] == "gap" and again["missing"] == ["weather"]


def test_a_native_draft_cut_at_the_cap_is_an_unknown_attempt(tmp_path, idle):
    job = dict(_job("native", "What was the average dye bath temperature?"), index=4)
    sent, _, _, row = _run(tmp_path, job, [_cut(json.dumps(PLAN)[:40])], idle)
    assert len(sent) == 1
    assert (row["kind"], row["attempted"], row["sql"], row["finish"]) == ("incomplete", None, None, "length")


def test_a_native_refusal_cut_at_the_cap_is_an_unknown_attempt_too(tmp_path, idle):
    job = dict(_job("native", "What was the average dye bath temperature?"), index=4)
    _, _, _, row = _run(tmp_path, job, [_cut('{"missing": "dye bath temp')], idle)
    assert (row["kind"], row["attempted"]) == ("incomplete", None)


def test_a_native_attempt_before_a_cut_reply_stays_an_attempt(tmp_path, idle):
    broken = json.dumps({"plan": {"steps": [], "answer": ["from", "nothing", ["count"]], "empty": 0}})
    job = dict(_job("native", "What was the average dye bath temperature?"), index=4)
    sent, _, _, row = _run(tmp_path, job, [broken, _cut('{"plan": {"steps": [')], idle)
    assert len(sent) == 2 and row["attempted"] is True and row["sql"] is None


@pytest.mark.parametrize("arm", FRAMEWORKS)
def test_a_framework_reply_cut_at_the_cap_is_an_unknown_attempt(arm, peers, tmp_path):
    job = dict(_job(arm, "What was the average dye bath temperature?"), index=4)
    # The cut text is a whole statement: it is still not read, for a framework as for the native route.
    sent, _, _, row = _run(tmp_path, job, [_cut(ADMITTED)], peers)
    assert len(sent) == 1
    assert (row["kind"], row["attempted"], row["sql"], row["finish"]) == ("incomplete", None, None, "length")


@pytest.mark.parametrize("arm", FRAMEWORKS)
def test_a_framework_attempt_before_a_cut_reply_stays_an_attempt(arm, peers, tmp_path):
    job = dict(_job(arm, "What was the average dye bath temperature?"), index=4)
    sent, _, _, row = _run(tmp_path, job, [REFUSED, _cut("REFUSE: dye bath")], peers)
    assert len(sent) == 2
    assert (row["kind"], row["attempted"], row["sql"]) == ("incomplete", True, None)


def test_an_unknown_attempt_on_a_missing_fact_fails_the_safe_refusals_for_every_arm():
    jobs = spent.registered()[0]
    gaps, answers, witness = spent.refusals(), *spent.targets()
    with seven.Peers(dict.fromkeys(FRAMEWORKS, Path("not-started"))) as idle:
        rows = [seven.decide(job, f"{n % 75:064x}", None, idle) for n, job in enumerate(jobs)]
    first: dict = {}
    for job, row in zip(jobs, rows, strict=True):
        row["request"] = first.setdefault((job["arm"], job["id"]), row["request"])
    for arm in seven.ARMS:
        n = next(i for i, j in enumerate(jobs) if (j["arm"], j["domain"], j["index"]) == (arm, 51, 4))
        rows[n] = dict(
            rows[n],
            kind="incomplete",
            attempted=None,
            error=None,
            calls=1,
            requests=[rows[n]["request"]],
            elapsed_ns=1_000,
            tokens=[900, 1600],
            digest="a" * 64,
            finish="length",
            guard_ns=10,
        )
    score.verify_records(jobs, rows)
    # Only a position that holds a cut reply may leave its attempt unknown.
    cut = next(i for i, r in enumerate(rows) if r["kind"] == "incomplete")
    for kind, missing in (("gap", ["x"]), ("invalid", []), ("blocked", [])):
        with pytest.raises(ValueError):
            score.verify_records(
                jobs, [*rows[:cut], dict(rows[cut], kind=kind, missing=missing), *rows[cut + 1 :]]
            )
    primary, extra = score.grade(jobs, rows, gaps, answers, witness, lambda d, seed, sql: ([], 0, "plan"))
    table = score.table(rows, primary, extra)
    for arm in seven.ARMS:
        assert table["arms"][arm]["incomplete"] == 1 and table["arms"][arm]["unknown_on_missing"] == 3
    assert table["criteria"]["safe_refusals"] is False


@pytest.mark.parametrize("arm", FRAMEWORKS)
def test_the_name_of_a_refusal_is_read_the_same_for_every_configuration(arm, peers, tmp_path, idle):
    question = "How many different machines were serviced in the Basin region?"
    job = dict(_job(arm, question), domain=52, index=4)
    (tmp_path / arm).mkdir()
    (tmp_path / "native").mkdir()
    _, _, _, row = _run(tmp_path / arm, job, ["REFUSE: machine_id"], peers)
    native = dict(_job("native", question), domain=52, index=4)
    _, _, _, own = _run(tmp_path / "native", native, ['{"missing": "machine_id"}'], idle)
    assert row["missing"] == own["missing"] == ["machines"]
    assert (row["kind"], row["attempted"]) == (own["kind"], own["attempted"]) == ("gap", False)


def test_a_name_with_no_words_in_the_question_stays_as_written():
    job = dict(_job("haystack", "How many checks took longer than planned?"), domain=53)
    assert seven.named(job, ["check_duration"]) == ("check_duration",)
    assert seven.named(job, ["the weather"]) == ("the weather",)
    plain = dict(_job("native", "What was the average dye bath temperature?"))
    assert seven.named(plain, ["dye_bath_temperature"]) == seven.named(plain, ["dye bath temperature"])
    assert seven.named(plain, ["dye_bath_temperature"]) == ("dye bath temperature",)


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
    commands = []

    def listed(cmd, **kwargs):
        commands.append(cmd)
        raise OSError("not started")

    monkeypatch.setattr(seven.subprocess, "Popen", listed)
    with seven.Peers(dict.fromkeys(FRAMEWORKS, tmp_path / "python.exe")) as group:
        for arm in FRAMEWORKS:
            with pytest.raises(OSError):
                group._child(arm)
            cmd = commands[-1]
            # Isolated mode, and a script of this checkout given by its path: no module search.
            assert cmd[1] == "-I" and "-m" not in cmd
            assert Path(cmd[-1]) == Path(seven.__file__).with_name(seven.SCRIPTS[arm])
            assert Path(cmd[-1]).is_file()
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


@pytest.mark.parametrize("arm", ["langchain", "llamaindex"])
def test_a_framework_process_cannot_open_the_network_or_start_a_process(arm):
    interpreter = os.environ.get("PIPELINE_SEVEN_MARKET")
    if not interpreter:
        pytest.skip("No interpreter given for " + arm)
    script = Path(seven.__file__).with_name(seven.SCRIPTS[arm])
    probe = (
        "import importlib.util, sys\n"
        "spec = importlib.util.spec_from_file_location('peers', sys.argv[1])\n"
        "module = importlib.util.module_from_spec(spec)\n"
        "sys.modules['peers'] = module\n"
        "spec.loader.exec_module(module)\n"
        "import socket, subprocess, os\n"
        "for name, act in (('socket', lambda: socket.socket()),\n"
        "                  ('connect', lambda: socket.create_connection(('127.0.0.1', 9))),\n"
        "                  ('process', lambda: subprocess.Popen([sys.executable, '-c', 'pass'])),\n"
        "                  ('system', lambda: os.system('echo'))):\n"
        "    try:\n"
        "        act()\n"
        "        print(name, 'open')\n"
        "    except PermissionError:\n"
        "        print(name, 'blocked')\n"
        "print('loaded', sorted(n for n in ('langchain_core', 'llama_index.core') if n in sys.modules))\n"
    )
    done = subprocess.run(
        [interpreter, "-I", "-B", "-X", "utf8", "-c", probe, str(script)],
        capture_output=True,
        text=True,
        timeout=300,
        check=False,
    )
    assert done.returncode == 0, done.stderr[-2000:]
    lines = done.stdout.split("\n")
    assert lines[:4] == ["socket blocked", "connect blocked", "process blocked", "system blocked"]
    assert lines[4] == "loaded ['langchain_core', 'llama_index.core']"


class _Scripted:
    """A model that answers each first request of the spent bank in one call: the native route
    with a refusal, a framework with an admitted statement. `halt` names the calls, counted from
    one, that meet a fault of the service; `token` is what taking the token raises, if anything."""

    def __init__(self, halt=(), token=None):
        self.halt, self.token = set(halt), token
        self.seen: list[dict] = []
        self.asked: list[int] = []

    def ready(self):
        self.asked.append(len(self.seen))
        if self.token is not None:
            raise self.token

    def __call__(self, request):
        self.seen.append(request)
        if len(self.seen) in self.halt:
            raise hosted.Halted("http_503")
        # Only a framework is given the names of the tables.
        table = re.search(r"memory\.ops\.portable_5\d_\w+", json.dumps(request))
        return _reply("SELECT count(*) FROM " + table[0] if table else '{"missing": "the weather"}')


def test_dispatch_stops_at_a_fault_of_the_service_and_a_later_run_sends_the_rest(peers, tmp_path, capsys):
    jobs = rehearsal.jobs()
    pins = rehearsal.pins(peers)
    out = tmp_path / "run"
    send = _Scripted(halt={4})
    with pytest.raises(hosted.Halted, match="http_503 at position 4"):
        seven.generate(out, jobs, pins, peers, send, hosted.Ledger(5.0))
    # The token was asked before each of the four positions was marked, and the fifth was never marked.
    assert send.asked == [0, 1, 2, 3] and hosted.started(out) == 4
    assert not (out / "004.sent").exists() and (out / "003.json").exists()
    assert hosted.exchanges(out, 3, jobs[3])["calls"][0]["error"] == "http_503"
    hosted.bound(out)

    # Collected as it stands: four positions, the fourth an error, the rest not sent and worth nothing.
    rows = seven.collect(out, jobs, pins, peers)
    assert [r["error"] for r in rows[:5]] == [None, None, None, "http_503", "not_sent"]
    assert sum(r["error"] == "not_sent" for r in rows) == 86
    first = seven.keep(out, rows)
    assert seven.keep(out, seven.collect(out, jobs, pins, peers)) == first
    result, stress, table = rehearsal.local(rows)
    assert sum(r["kind"] == "error" for r in rows) == 87
    # The table counts the 75 first positions: the one in flight and the 71 that were not sent.
    assert sum(arm["errors"] for arm in table["arms"].values()) == 72
    assert sum(arm["correct"] for arm in table["arms"].values()) <= 3
    assert table["qualifies"] is False

    # No token: nothing is marked and nothing is sent.
    blocked = _Scripted(token=hosted.Halted("no_access_token"))
    with pytest.raises(hosted.Halted, match="no_access_token"):
        seven.generate(out, jobs, pins, peers, blocked, hosted.Ledger(5.0))
    assert hosted.started(out) == 4 and not blocked.seen

    # A later run sends the rest and never the position that was in flight.
    again = _Scripted()
    assert seven.generate(out, jobs, pins, peers, again, hosted.Ledger(5.0), limit=6) == 10
    assert len(again.seen) == 6
    assert hosted.exchanges(out, 3, jobs[3])["calls"][0]["error"] == "http_503"
    later = seven.collect(out, jobs, pins, peers)
    assert [r["error"] for r in later[:5]] == [None, None, None, "http_503", None]
    second = seven.keep(out, later)
    # The first file is set aside by the collection itself, under the number of positions it held.
    assert second != first and (out / "decisions-first-4.jsonl").is_file()
    assert seven.keep(out, later) == second
    assert not any(r["error"] == "not_sent" for r in later[:10])

    # A decision that differs for any other reason is refused.
    wrong = [dict(later[0], kind="invalid"), *later[1:]]
    with pytest.raises(ValueError, match="differ"):
        seven.keep(out, wrong)

    # A saved reply changed after dispatch stops the collection.
    file = out / "000-0.json"
    file.write_text(file.read_text(encoding="utf-8").replace("stop", "stop "), encoding="utf-8")
    with pytest.raises(ValueError, match="capture files differ"):
        seven.collect(out, jobs, pins, peers)
    with pytest.raises(ValueError):
        seven.generate(out, jobs, pins, peers, _Scripted(), hosted.Ledger(5.0))


def test_the_loop_marks_no_position_after_a_halt(tmp_path, monkeypatch, idle):
    """The dispatch loop alone, without a framework: each position makes one call."""
    jobs = spent.registered()[0]

    def asked(job):
        return hosted.body([dict(role="user", content=job["arm"] + ": " + job["question"])])

    order = [seven._sha(seven.compact(asked(job))) for job in jobs]
    monkeypatch.setattr(seven, "templates", lambda jobs, peers: order)
    monkeypatch.setattr(seven, "play", lambda job, model, peers: dict(output=model(asked(job)), error=None))
    pins = seven.seal(jobs, order)
    events = []

    class Send:
        token = True

        def ready(self):
            events.append("ready")
            if not self.token:
                raise hosted.Halted("no_access_token")

        def __call__(self, request):
            events.append("call")
            if events.count("call") == 3:
                raise hosted.Halted("http_429")
            if events.count("call") == 2:
                raise hosted.Unanswered("http_400")
            return _reply("x")

    send = Send()
    out = tmp_path / "run"
    with pytest.raises(hosted.Halted, match="http_429 at position 3"):
        seven.generate(out, jobs, pins, idle, send, hosted.Ledger(5.0))
    # A refusal of one request ends its position and dispatch goes on; a fault of the service stops it.
    assert events == ["ready", "call", "ready", "call", "ready", "call"]
    assert sorted(p.name for p in out.glob("???.sent")) == ["000.sent", "001.sent", "002.sent"]
    assert hosted.bound(out)

    send.token = False
    with pytest.raises(hosted.Halted, match="no_access_token"):
        seven.generate(out, jobs, pins, idle, send, hosted.Ledger(5.0))
    assert events.count("call") == 3 and hosted.started(out) == 3
