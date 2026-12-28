"""The model calls of the hosted comparison: one deployment, at most three calls a position,
one completion-token cap, a private marker before every request and a spending cap in euros.

Every configuration reaches the same deployment through `Position`, the calls of one position:

    before a request    the spending cap is checked, then the marker `NNN-K.sent` is written with
                        the identity of the job and the digest of the request
    the request         is sent once. No request is sent again, whatever the answer
    after the reply     `NNN-K.json` holds the reply as it arrived, or the error, and the time

A position whose marker `NNN.sent` exists and whose record `NNN.json` does not was interrupted:
it is closed as lost and never started again. `Saved` serves the same records offline, so every
decision is rebuilt without the deployment.

The access token is read from the signed-in command line in memory and is never written, logged
or returned. Spending is computed from the token counts the deployment reports.
"""

from __future__ import annotations

import json
import os
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

from trial.postgres_load import _sha
from trial.span_draft_model import DEPLOYMENT, ENDPOINT, RESOURCE, cost
from trial.span_draft_prompt import DRAFT_TOKENS
from trial.suggestion_catalog import compact

CALLS = 3
TOKENS = DRAFT_TOKENS
EFFORT = "none"
TOKEN_SECONDS = 1500
TIMEOUT = 180
# The most one position can cost: three calls, each with a generous allowance of input tokens
# and the whole completion cap. A position starts only when the cap leaves room for this.
INPUT_ALLOWANCE = 16_000
_MARK = "{:03d}"

# One request to the deployment: the body in, the reply out. Raises `Unanswered` with a short
# name where no reply is to be had.
Send = Callable[[dict], dict]


class BudgetReached(RuntimeError):
    """The spending cap leaves no room for another position."""


class Unanswered(RuntimeError):
    """The deployment gave no reply to a request."""


class Changed(ValueError):
    """A configuration asks for a request that its position did not send in that place."""


def require(condition: object) -> None:
    if not condition:
        raise ValueError("Incomplete or inconsistent trial input")


def body(messages: list[dict]) -> dict:
    """The request of a framework call: the messages its handler built, and the conditions that
    are the same for every configuration."""
    return dict(model=DEPLOYMENT, messages=messages, max_completion_tokens=TOKENS, reasoning_effort=EFFORT)


def conforms(request: dict) -> bool:
    """Whether a request keeps the common conditions: the deployment, no reasoning effort, a
    completion cap within the common one, messages only, and nothing that reads data."""
    allowed = {"model", "messages", "max_completion_tokens", "reasoning_effort", "response_format"}
    messages = request.get("messages")
    limit = request.get("max_completion_tokens")
    return (
        set(request) <= allowed
        and request.get("model") == DEPLOYMENT
        and request.get("reasoning_effort") == EFFORT
        and type(limit) is int
        and 0 < limit <= TOKENS
        and request.get("response_format") in (None, {"type": "json_object"})
        and isinstance(messages, list)
        and bool(messages)
        and all(
            isinstance(m, dict)
            and set(m) == {"role", "content"}
            and m["role"] in ("system", "user", "assistant")
            and isinstance(m["content"], str)
            for m in messages
        )
    )


def reserve() -> float:
    """What one position may cost at most, in euros."""
    return CALLS * cost(dict(usage=dict(prompt_tokens=INPUT_ALLOWANCE, completion_tokens=TOKENS)))


def content(reply: object) -> str | None:
    """The text of a reply that is one finished choice, or None."""
    if not isinstance(reply, dict):
        return None
    choices = reply.get("choices")
    if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
        return None
    message = choices[0].get("message")
    if choices[0].get("finish_reason") != "stop" or not isinstance(message, dict):
        return None
    text = message.get("content")
    return text if isinstance(text, str) else None


def usage(reply: object) -> tuple[int, int]:
    """The input and output tokens a reply reports; zero where it reports none."""
    counts = reply.get("usage") if isinstance(reply, dict) else None
    if not isinstance(counts, dict):
        return 0, 0
    found = [counts.get(name) for name in ("prompt_tokens", "completion_tokens")]
    first, second = (n if type(n) is int and n >= 0 else 0 for n in found)
    return first, second


class Hosted:
    """The deployment, through the identity of the signed-in command line. One attempt a request."""

    def __init__(self) -> None:
        self._token = ""
        self._since = 0.0

    def __call__(self, request: dict) -> dict:
        require(conforms(request))
        call = urllib.request.Request(
            ENDPOINT,
            data=json.dumps(request).encode("utf-8"),
            headers={"Content-Type": "application/json", "Authorization": "Bearer " + self._bearer()},
            method="POST",
        )
        try:
            with urllib.request.urlopen(call, timeout=TIMEOUT) as response:
                reply = json.loads(response.read().decode("utf-8"))
        except urllib.error.HTTPError as error:
            raise Unanswered(f"http_{error.code}") from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise Unanswered("unreachable") from None
        except ValueError:
            raise Unanswered("unreadable") from None
        if not isinstance(reply, dict):
            raise Unanswered("unreadable")
        return reply

    def _bearer(self) -> str:
        if not self._token or time.monotonic() - self._since > TOKEN_SECONDS:
            done = subprocess.run(
                [
                    "az.cmd",
                    "account",
                    "get-access-token",
                    "--resource",
                    RESOURCE,
                    "--query",
                    "accessToken",
                    "-o",
                    "tsv",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            if done.returncode != 0 or not done.stdout.strip():
                raise Unanswered("no_access_token")
            self._token = done.stdout.strip()
            self._since = time.monotonic()
        return self._token


class Ledger:
    """What the saved replies of some folders cost, against a cap in euros."""

    def __init__(self, cap: float, folders: tuple[Path, ...] = ()):
        require(type(cap) in (int, float) and cap > 0)
        self.cap = float(cap)
        self.spent = 0.0
        for folder in folders:
            for file in sorted(folder.rglob("???-?.json")) if folder.is_dir() else ():
                self.spent += cost(json.loads(file.read_text(encoding="utf-8")).get("reply") or {})

    def add(self, reply: dict) -> None:
        self.spent += cost(reply)

    def room(self, needed: float = 0.0) -> None:
        """Raise unless the cap leaves room for `needed` more euros."""
        if self.spent + needed > self.cap or self.spent >= self.cap:
            raise BudgetReached(f"{self.spent:.4f} of {self.cap:.2f} euros spent")


def identity(job: dict) -> str:
    return _sha(compact(job))


class Position:
    """The calls of one position. Calling it with a request gives the reply, or None where the
    deployment gave none or the three calls are used."""

    def __init__(self, out: Path, index: int, job: dict, send: Send, ledger: Ledger):
        self.out, self.index, self.job = out, index, identity(job)
        self.send, self.ledger = send, ledger
        self.calls = 0
        self.error: str | None = None

    def open(self) -> None:
        """Mark the position as started. A started position is never started again."""
        self.ledger.room(reserve())
        _save(self.out / (_MARK.format(self.index) + ".sent"), dict(job=self.job))

    def __call__(self, request: dict) -> dict | None:
        require(conforms(request))
        if self.calls >= CALLS:
            self.error = self.error or "calls_exhausted"
            return None
        self.ledger.room()
        k = self.calls
        self.calls += 1
        stem = f"{_MARK.format(self.index)}-{k}"
        record: dict = dict(job=self.job, call=k, request=_sha(compact(request)))
        _save(self.out / (stem + ".sent"), record)
        reply: dict | None = None
        started = time.perf_counter_ns()
        try:
            reply = self.send(request)
            record.update(reply=reply, error=None)
            self.ledger.add(reply)
        except Unanswered as stop:
            record.update(reply=None, error=str(stop))
            self.error = self.error or str(stop)
        record["elapsed_ns"] = time.perf_counter_ns() - started
        _save(self.out / (stem + ".json"), record)
        return reply

    def close(self) -> None:
        _save(self.out / (_MARK.format(self.index) + ".json"), dict(job=self.job, calls=self.calls))


def exchanges(out: Path, index: int, job: dict) -> dict:
    """What is saved of one position: whether it finished, and its calls in order, each with the
    digest of its request, its reply or error and its time. A call whose reply was never saved
    is lost in flight."""
    stem = _MARK.format(index)
    key = identity(job)
    require(_load(out / (stem + ".sent")) == dict(job=key))
    final = out / (stem + ".json")
    calls = []
    for k in range(CALLS):
        marker = out / f"{stem}-{k}.sent"
        if not marker.exists():
            break
        sent = _load(marker)
        require(sent["job"] == key and sent["call"] == k)
        saved = out / f"{stem}-{k}.json"
        if saved.exists():
            record = _load(saved)
            require(all(record[name] == sent[name] for name in ("job", "call", "request")))
            require(type(record["elapsed_ns"]) is int and record["elapsed_ns"] > 0)
        else:
            record = dict(sent, reply=None, error="lost_in_flight", elapsed_ns=None)
        calls.append(record)
    require(not any((out / f"{stem}-{k}.sent").exists() for k in range(len(calls), CALLS + 1)))
    finished = final.exists()
    if finished:
        require(_load(final) == dict(job=key, calls=len(calls)))
    return dict(finished=finished, calls=calls)


class Saved:
    """The saved calls of one position, served in place of the deployment. With `ordered`, a
    request must be the next one the position sent; without, any one it sent. Any other request
    raises `Changed`: the configuration builds another request than it sent. `served` holds the
    numbers of the calls that were asked for."""

    def __init__(self, calls: list[dict], *, ordered: bool):
        self.records = calls
        self.ordered = ordered
        self.served: set[int] = set()

    def __call__(self, request: dict) -> dict | None:
        require(conforms(request))
        key = _sha(compact(request))
        if self.ordered:
            k = len(self.served)
            if k >= len(self.records) or self.records[k]["request"] != key:
                raise Changed("A request that the position did not send in this place")
        else:
            found = [k for k, record in enumerate(self.records) if record["request"] == key]
            if not found:
                raise Changed("A request that the position did not send")
            k = found[0]
        self.served.add(k)
        return self.records[k]["reply"]


def started(out: Path) -> int:
    """How many positions of a folder were started. They are the first ones, without a gap."""
    markers = {p.name for p in out.glob("???.sent")}
    require(markers == {_MARK.format(i) + ".sent" for i in range(len(markers))})
    stems = {p.name[:3] for p in out.glob("???-?.*")} | {p.stem for p in out.glob("???.json")}
    require(stems <= {_MARK.format(i) for i in range(len(markers))})
    return len(markers)


def _save(path: Path, record: dict) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as log:
        log.write(json.dumps(record, ensure_ascii=True, sort_keys=True, allow_nan=False) + "\n")
        log.flush()
        os.fsync(log.fileno())


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))
