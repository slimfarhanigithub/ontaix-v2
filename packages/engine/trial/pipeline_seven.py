"""The hosted comparison: five configurations, one deployment, at most three model calls a position.

    native        the drafting route with its chosen checks and its repair turn: a draft, at
                  most one repair, one comparison of the question with the compiled plan
    langchain     `create_sql_query_chain`, corrected by `RetryWithErrorOutputParser`
    llamaindex    `NLSQLRetriever` in `NLSQLTableQueryEngine`, corrected by `RetryQueryEngine`
    haystack      a prompt builder and a generator, corrected by a validator loop
    pydantic_ai   an agent, corrected by an output validator that raises `ModelRetry`

Each framework runs in its own process and environment (`pipeline_seven_peers`,
`pipeline_seven_haystack`, `pipeline_seven_pydantic`). It never holds the access token: every
request it builds comes back to this process, which sends it, counts it and saves the reply. Its
correction step is told what `finding` says of its last reply: nothing for a reply that the
common decision accepts, otherwise the refusal of the common admission in words. A request holds
the authorised schema, the question, earlier replies of the same position and such findings,
never a row, a tool or an answer.

Generation saves the calls and decides nothing. `collect` rebuilds every decision from the saved
calls alone: it runs each configuration again on the saved replies and requires the requests it
sent. A statement is admitted by `pipeline_seven_admission.screen` for all five.

Three rules are the same for all five configurations:

    attempt        a position counts as an attempt when any of its complete replies was one,
                   also where a later reply refuses
    cut reply      a reply cut at the token cap is not read. A position that holds one and no
                   complete reply that was an attempt has an unknown attempt (None)
    missing fact   the name of a refusal is read with underscores as spaces and taken as the
                   words of the question it stands for; a name with no such words stays as
                   written

Dispatch stops before the next position is marked when a request meets a fault the next one
would meet too (`pipeline_seven_model.Halted`). The position in flight is closed with what it
holds and is never sent again; a later run sends the positions that were not started.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from time import perf_counter_ns

from trial import pipeline_seven_admission as admission
from trial import pipeline_seven_model as hosted
from trial import portable_admission, portable_requests, span_draft_name
from trial.candidate_adapter import Decision
from trial.end_to_end import ARMS, require
from trial.framework_compare import ADDITIONAL, payload, read_peer
from trial.portable_fixtures import binding
from trial.postgres_load import _sha
from trial.span_draft_catalog import catalog
from trial.span_draft_path import CHOSEN, read
from trial.span_draft_path import Path as Route
from trial.span_draft_plan import PlanError, compile_plan
from trial.suggestion_catalog import compact

ENGINE = Path(__file__).resolve().parents[1]
SCRIPTS = {
    "langchain": "pipeline_seven_peers.py",
    "llamaindex": "pipeline_seven_peers.py",
    "haystack": "pipeline_seven_haystack.py",
    "pydantic_ai": "pipeline_seven_pydantic.py",
}
FILLER = "REFUSE: unavailable"
_FORMAT = "The reply is neither one SELECT statement nor REFUSE: followed only by the missing field name."
_REFUSAL = "A refusal names only the missing field, without a figure and without SQL."
_COMMON = "The statement is not admitted by the common checks of the authorised schema."

# A model call of a position: the request in, the reply out, or None where there is none.
Model = Callable[[dict], dict | None]


class Peers:
    """The framework configurations as child processes, one per framework, started on first use.

    A child gets the schema and the question of one position on its standard input and nothing
    of the environment of this process but what an interpreter needs to start.
    """

    def __init__(self, interpreters: dict[str, Path]):
        require(set(interpreters) == set(ARMS) - {"native"})
        self.interpreters = interpreters
        self.children: dict[str, subprocess.Popen] = {}
        self.home = tempfile.TemporaryDirectory()

    def __enter__(self) -> Peers:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def close(self) -> None:
        for child in self.children.values():
            _end(child)
        self.children.clear()
        self.home.cleanup()

    def run(self, job: dict, ask: Callable[[list[dict]], str | None], found: Callable[[str], str]) -> dict:
        """One position through its framework: `ask` is the model, `found` the finding on a
        reply. Gives the last output of the framework and the name of an error, if any."""
        arm = job["arm"]
        packet = portable_requests.peer(job)
        if arm in ADDITIONAL:
            del packet["arm"]
        child = self._child(arm)
        try:
            return _converse(child, dict(packet, calls=hosted.CALLS), ask, found)
        except BaseException:
            # A child that stopped in the middle of a position is not asked again.
            _end(self.children.pop(arm))
            raise

    def _child(self, arm: str) -> subprocess.Popen:
        child = self.children.get(arm)
        if child is not None and child.poll() is None:
            return child
        interpreter = str(self.interpreters[arm].resolve())
        # Isolated: no variable of the environment and no folder of this checkout reach the
        # interpreter, and each script blocks the network before it loads its framework.
        cmd = [interpreter, "-I", "-B", "-X", "utf8", str(Path(__file__).with_name(SCRIPTS[arm]))]
        keep = {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP"}
        env = {k: v for k, v in os.environ.items() if k.upper() in keep}
        env.update(PYTHONUTF8="1", OTEL_SDK_DISABLED="true", DO_NOT_TRACK="1")
        env.update(HOME=self.home.name, USERPROFILE=self.home.name)
        child = subprocess.Popen(
            cmd,
            cwd=ENGINE,
            env=env,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            encoding="utf-8",
        )
        self.children[arm] = child
        return child


def finding(job: dict, text: str) -> str:
    """What the correction step of a framework is told about a reply: "" for a reply the common
    decision accepts as a statement or as a named refusal, otherwise why not."""
    if peer_decision(job, text).kind in ("sql", "gap"):
        return ""
    parsed = read_peer(text)
    if "gap" in parsed:
        return _REFUSAL
    if "sql" not in parsed:
        return _FORMAT
    return admission.finding(parsed["sql"], binding(job["domain"])) or _COMMON


def peer_decision(job: dict, text: str) -> Decision:
    """The common decision on the output of a framework: the common channel checks and the
    replay of the shared admission, then the admission of this comparison. A statement that the
    shared screen refuses only for a match with a grouped step on its group columns is admitted
    as written; an admitted statement that compares a column with itself in a set operation is
    refused."""
    require(job["arm"] in ARMS and job["arm"] != "native" and isinstance(text, str))
    release = binding(job["domain"])
    parsed = read_peer(text)
    decision = portable_admission.assess(job, payload(text), parsed, release)
    if decision.kind == "sql":
        if decision.sql is None or admission.screen(decision.sql, release) is not None:
            return Decision("blocked", True, decision.digest)
        return decision
    written = parsed.get("sql")
    if decision.kind == "blocked" and decision.attempted and isinstance(written, str):
        further = portable_admission.screen(written, release) == "join"
        if further and admission.screen(written, release) is None:
            return Decision("sql", True, decision.digest, sql=written, proposed=compact(dict(sql=written)))
    return decision


def named(job: dict, missing: tuple[str, ...] | list[str]) -> tuple[str, ...]:
    """The names of a refusal as the grading reads them, for every configuration alike: with
    underscores as spaces, and as the words of the question a name stands for where the
    question has such words. No model and no data take part."""
    release = binding(job["domain"])
    out = []
    for name in missing:
        plain = " ".join(name.replace("_", " ").split())
        out.append(span_draft_name.phrase(plain, job["question"], release) or name)
    return tuple(out)


def first_request(job: dict, peers: Peers) -> dict:
    """The first request of a position, which depends on the question and the release alone."""
    if job["arm"] == "native":
        return Route(_none, CHOSEN, repair=True).request(job["question"], binding(job["domain"]))
    seen: list[dict] = []

    def ask(messages: list[dict]) -> str:
        seen.append(hosted.body(messages))
        return FILLER

    result = peers.run(job, ask, lambda text: "")
    require(len(seen) == 1 and result == dict(output=FILLER, error=None))
    return seen[0]


def templates(jobs: list[dict], peers: Peers) -> list[str]:
    """The digest of the first request of every position. A repeat has the request of its
    original, and every request keeps the common conditions and holds the question once."""
    require(len(jobs) == 90)
    pins: dict[tuple[str, str], str] = {}
    for job in jobs:
        key = (job["arm"], job["id"])
        if key not in pins:
            request = first_request(job, peers)
            require(hosted.conforms(request))
            rendered = "\n".join(m["content"] for m in request["messages"])
            require(rendered.count(job["question"]) == 1)
            pins[key] = _sha(compact(request))
    return [pins[job["arm"], job["id"]] for job in jobs]


def seal(jobs: list[dict], order: list[str]) -> dict:
    require(len(jobs) == len(order) == 90)
    bank = [{k: j[k] for k in ("domain", "index", "question")} for j in jobs[:75:5]]
    require(compact(jobs) == compact(portable_requests._ordered(bank)))
    return dict(jobs=_sha(compact(jobs)), order=order)


def play(job: dict, model: Model, peers: Peers) -> dict:
    """One position through its configuration with the given model."""
    if job["arm"] == "native":
        question, release = job["question"], binding(job["domain"])
        route = Route(model, CHOSEN, repair=True)
        reply = model(route.request(question, release))
        if reply is None:
            return dict(output=None, error="no reply")
        found = route.outcome(question, reply, release)
        return dict(output=found.kind, error=None)

    def ask(messages: list[dict]) -> str | None:
        return hosted.content(model(hosted.body(messages)))

    return peers.run(job, ask, lambda text: finding(job, text))


def generate(
    out: Path,
    jobs: list[dict],
    pins: dict,
    peers: Peers,
    send: hosted.Send,
    ledger: hosted.Ledger,
    limit: int | None = None,
) -> int:
    """Send the positions that were not started, in order, at most `limit` of them. Before a
    position is marked the spending cap must leave room (`BudgetReached`) and the deployment
    must be ready (`Halted`). After a position that met a fault the next one would meet too,
    dispatch stops with `Halted`. Gives the number of positions started in all."""
    require(pins == seal(jobs, templates(jobs, peers)))
    out.mkdir(parents=True, exist_ok=True)
    file = out / "requests.json"
    if not file.exists():
        require(not any(out.iterdir()))
        hosted._save(file, pins)
    require(hosted._load(file) == pins)
    hosted.bind(out)
    done = hosted.started(out)
    end = len(jobs) if limit is None else min(len(jobs), done + limit)
    for i in range(done, end):
        job = jobs[i]
        position = hosted.Position(out, i, job, send, ledger)
        hosted.ready(send)
        position.open()

        def model(request: dict, position=position, pin=pins["order"][i]) -> dict | None:
            require(position.calls > 0 or _sha(compact(request)) == pin)
            return position(request)

        try:
            result = play(job, model, peers)
            note = result["error"] or position.error or "received"
        except Stopped:
            # The position is kept with the calls it made and is decided as an error.
            note = "configuration stopped"
        position.close()
        hosted.bind(out)
        print(i + 1, job["arm"], position.calls, note, flush=True)
        if position.halted:
            raise hosted.Halted(
                f"{position.halted} at position {i + 1}; the positions after it are not started"
            )
    return hosted.started(out)


def collect(out: Path, jobs: list[dict], pins: dict, peers: Peers) -> list[dict]:
    """The decision of every position, rebuilt from the saved calls, which must be the bound
    ones. A position that was not started is recorded as not sent."""
    require(hosted._load(out / "requests.json") == pins == seal(jobs, pins["order"]))
    hosted.bound(out)
    done = hosted.started(out)
    rows = []
    for i, (job, pin) in enumerate(zip(jobs, pins["order"], strict=True)):
        saved = hosted.exchanges(out, i, job) if i < done else None
        rows.append(decide(job, pin, saved, peers))
    confirm_all(jobs, rows)
    return rows


def keep(out: Path, rows: list[dict]) -> str:
    """Save the decisions of a folder as `decisions.jsonl` and give the digest of the file in
    force. A file that holds the same decisions stays. A file written while positions were not
    sent is set aside under the number of positions it held, when every other record of it is
    unchanged. Any other difference is refused."""
    path = out / "decisions.jsonl"
    raw = "".join(compact(r) + "\n" for r in rows)
    if path.exists():
        previous = path.read_text(encoding="utf-8")
        old = [json.loads(line) for line in previous.splitlines()]
        require(len(old) == len(rows))
        same = [_fixed(a) == _fixed(b) for a, b in zip(old, rows, strict=True)]
        if all(same):
            return _sha(previous)
        if not all(s or a["error"] == "not_sent" for s, a in zip(same, old, strict=True)):
            raise ValueError("The saved decisions differ from the saved calls")
        aside = out / f"decisions-first-{sum(a['error'] != 'not_sent' for a in old)}.jsonl"
        require(not aside.exists())
        os.replace(path, aside)
    with path.open("x", encoding="utf-8", newline="\n") as log:
        log.write(raw)
        log.flush()
        os.fsync(log.fileno())
    return _sha(raw)


def _fixed(row: dict) -> dict:
    """A record without the one field that is measured anew at each decision."""
    return {k: v for k, v in row.items() if k != "guard_ns"}


def decide(job: dict, pin: str, saved: dict | None, peers: Peers) -> dict:
    """The record of one position from its saved calls; None for a position that was not sent."""
    calls: list[dict] = saved["calls"] if saved else []
    row = {k: job[k] for k in ("arm", "domain", "repeat", "index")}
    tokens = [hosted.usage(c["reply"]) for c in calls]
    spent = [c["elapsed_ns"] for c in calls if c["elapsed_ns"] is not None]
    row.update(
        job=hosted.identity(job),
        request=pin,
        calls=len(calls),
        requests=[c["request"] for c in calls],
        elapsed_ns=sum(spent) if spent else None,
        tokens=[sum(t[0] for t in tokens), sum(t[1] for t in tokens)] if calls else None,
        error=None,
        kind="error",
        attempted=None,
        sql=None,
        missing=[],
        digest=None,
        text_sha=None,
        finish=None,
    )
    if saved is None:
        return dict(row, error="not_sent")
    require(not calls or calls[0]["request"] == pin)
    texts = [hosted.content(c["reply"]) for c in calls]
    if not saved["finished"] or not calls or calls[0]["reply"] is None:
        error = next((c["error"] for c in calls if c["error"]), None)
        error = error or ("no_request" if saved["finished"] else "lost_in_flight")
        return dict(row, error=error, attempted=_earlier(job, texts) or None)
    start = perf_counter_ns()
    try:
        decision = _native(job, calls, row) if job["arm"] == "native" else _peer(job, calls, peers)
    except _Unanswered as stop:
        return dict(row, error=str(stop), attempted=_earlier(job, texts) or None)
    attempted: bool | None = decision.attempted or _earlier(job, texts)
    if not attempted and any(c["reply"] is not None and t is None for c, t in zip(calls, texts, strict=True)):
        # A reply that was cut is not read, so nobody knows whether it was an attempt.
        attempted = None
    row.update(
        guard_ns=perf_counter_ns() - start,
        kind=decision.kind,
        attempted=attempted,
        digest=decision.digest,
        sql=decision.sql,
        missing=list(named(job, decision.missing)),
        finish=_finish(calls),
    )
    if decision.kind != "incomplete":
        row["text_sha"] = decision.digest
    return row


def confirmed(row: dict, job: dict) -> None:
    """Bind a record to its job and an admitted statement to the admission; a native statement
    to the typed plan it was compiled from, which the record holds as its JSON text."""
    release = binding(job["domain"])
    require(row["job"] == hosted.identity(job))
    require(all(row[k] == job[k] for k in ("arm", "domain", "repeat", "index")))
    kind = row["kind"]
    if kind == "sql":
        require(row["attempted"] is True and admission.screen(row["sql"], release) is None)
    if job["arm"] != "native":
        require(not {"typed", "checks"}.intersection(row))
        return
    if kind != "sql":
        require("typed" not in row)
        return
    try:
        compiled = compile_plan(json.loads(row["typed"]), catalog(release))
    except (PlanError, TypeError, ValueError):
        raise ValueError("A typed plan that does not compile") from None
    require(compiled.sql == row["sql"])


def confirm_all(jobs: list[dict], rows: list[dict]) -> None:
    from trial.pipeline_seven_score import verify_records

    verify_records(jobs, rows)
    for job, row in zip(jobs, rows, strict=True):
        confirmed(row, job)


class Stopped(RuntimeError):
    """A framework process ended in the middle of a position."""


class _Unanswered(RuntimeError):
    """A position whose configuration ended without an output."""


def _native(job: dict, calls: list[dict], row: dict) -> Decision:
    question, release = job["question"], binding(job["domain"])
    model = hosted.Saved(calls, ordered=False)
    route = Route(model, CHOSEN, repair=True)
    require(_sha(compact(route.request(question, release))) == calls[0]["request"])
    reply = calls[0]["reply"]
    decision = route.decide(question, reply, release)
    require(model.served | {0} == set(range(len(calls))))
    if decision.kind != "sql":
        return decision
    plan = route.program(question, reply, release)
    if plan is None or plan["sql"] != decision.sql or decision.sql is None:
        raise ValueError("No matching typed plan")
    if admission.screen(decision.sql, release) is not None:
        return Decision("blocked", True, decision.digest)
    # The plan is kept as written: the order of its keys is the order of the columns it compiles to.
    row.update(typed=json.dumps(plan["typed"], ensure_ascii=True), checks=plan["roles"]["checks"])
    return decision


def _peer(job: dict, calls: list[dict], peers: Peers) -> Decision:
    model = hosted.Saved(calls, ordered=True)

    def ask(messages: list[dict]) -> str | None:
        return hosted.content(model(hosted.body(messages)))

    try:
        result = peers.run(job, ask, lambda text: finding(job, text))
    except Stopped:
        raise _Unanswered("configuration_stopped") from None
    require(model.served == set(range(len(calls))))
    last = calls[-1]["reply"]
    if result["error"] is not None or not isinstance(result["output"], str):
        if last is None:
            raise _Unanswered(calls[-1]["error"] or "no reply")
        wire = json.dumps(last, ensure_ascii=True, sort_keys=True, default=str)
        return Decision("incomplete", False, _sha(wire))
    decision = peer_decision(job, result["output"])
    return replace(decision, digest=_sha(result["output"]))


def _earlier(job: dict, texts: list[str | None]) -> bool:
    """Whether a reply of a position was an attempt at a figure."""
    if job["arm"] == "native":
        # Only the draft is read here: a repair follows nothing but a draft that was an attempt.
        first = texts[0] if texts else None
        return first is not None and read(first, binding(job["domain"])).kind in ("sql", "invalid")
    return any(text is not None and peer_decision(job, text).attempted for text in texts)


def _finish(calls: list[dict]) -> str | None:
    try:
        return calls[-1]["reply"]["choices"][0]["finish_reason"]
    except (KeyError, IndexError, TypeError):
        return None


def _none(request: dict) -> None:
    return None


def _converse(
    child: subprocess.Popen,
    packet: dict,
    ask: Callable[[list[dict]], str | None],
    found: Callable[[str], str],
) -> dict:
    stdin, stdout = child.stdin, child.stdout
    if stdin is None or stdout is None:
        raise RuntimeError("A configuration without pipes")

    def tell(message: dict) -> None:
        stdin.write(json.dumps(message, ensure_ascii=True) + "\n")
        stdin.flush()

    tell(packet)
    while True:
        line = stdout.readline()
        if not line:
            raise Stopped("A configuration ended in the middle of a position")
        message = json.loads(line)
        require(isinstance(message, dict) and len(message) == 1)
        if "request" in message:
            messages = message["request"]["messages"]
            require(set(message["request"]) == {"messages"} and isinstance(messages, list))
            tell(dict(text=ask(messages)))
        elif "check" in message:
            require(isinstance(message["check"], str))
            tell(dict(finding=found(message["check"])))
        else:
            result = message["result"]
            require(isinstance(result, dict) and set(result) == {"output", "error"})
            return result


def _end(child: subprocess.Popen) -> None:
    """End one child process of this object, by its own handle."""
    for pipe in (child.stdin, child.stdout):
        if pipe is not None:
            try:
                pipe.close()
            except OSError:
                pass
    try:
        child.wait(timeout=20)
    except subprocess.TimeoutExpired:
        child.terminate()
        child.wait(timeout=20)
