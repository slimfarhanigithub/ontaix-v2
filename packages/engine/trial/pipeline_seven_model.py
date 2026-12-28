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

A request without a reply is of two kinds. `Halted` is a fault that the next request would meet
too: no access token, a refusal of the identity (401, 403), a limit of the service (429), a
fault of the service (5xx), a deployment that cannot be reached, a reply that breaks off. The
position in flight ends there, and dispatch stops before another position is marked. Any other
`Unanswered` belongs to its one request (another 4xx, a reply that is no JSON object): its
position ends and dispatch goes on.

`bind` writes the digest of every capture file of a folder to `captures.json`, and `bound`
checks them, so the saved replies cannot change between dispatch and decision unnoticed.

The access token is read from the signed-in command line in memory, before a position is
marked, and again when its own expiry is near. It is never written, logged or returned. Spending
is computed from the token counts the deployment reports.
"""

from __future__ import annotations

import base64
import hashlib
import http.client
import json
import os
import re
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
# A token is replaced when it has less than this many seconds left: more than one position takes.
TOKEN_MARGIN = 600
TIMEOUT = 180
BOUND = "captures.json"
_CAPTURE = re.compile(r"requests\.json|\d{3}\.(?:sent|json)|\d{3}-\d\.(?:sent|json)")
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


class Halted(Unanswered):
    """No reply, for a reason the next request would meet too: dispatch stops."""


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
        self._expires = 0.0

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
            name = f"http_{error.code}"
            if error.code in (401, 403, 429) or error.code >= 500:
                raise Halted(name) from None
            raise Unanswered(name) from None
        except http.client.HTTPException:
            raise Halted("broken_reply") from None
        except (urllib.error.URLError, TimeoutError, OSError):
            raise Halted("unreachable") from None
        except ValueError:
            raise Unanswered("unreadable") from None
        if not isinstance(reply, dict):
            raise Unanswered("unreadable")
        return reply

    def ready(self) -> None:
        """Hold a token that outlives the next position, or raise `Halted`. Sends nothing."""
        self._bearer()

    def _bearer(self) -> str:
        if not self._token or self._expires - time.time() < TOKEN_MARGIN:
            self._token, self._expires = "", 0.0
            try:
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
            except OSError:
                raise Halted("no_access_token") from None
            token = done.stdout.strip() if done.returncode == 0 else ""
            expires = expiry(token)
            if not token or expires is None or expires - time.time() < TOKEN_MARGIN:
                raise Halted("no_access_token")
            self._token, self._expires = token, expires
        return self._token


def expiry(token: str) -> float | None:
    """When a bearer token ends, in seconds of the epoch, as its own claims say; None for a
    text that states no such time."""
    parts = token.split(".")
    if len(parts) != 3:
        return None
    try:
        claims = json.loads(base64.urlsafe_b64decode(parts[1] + "=" * (-len(parts[1]) % 4)))
    except (ValueError, UnicodeDecodeError):
        return None
    ends = claims.get("exp") if isinstance(claims, dict) else None
    return float(ends) if isinstance(ends, (int, float)) and not isinstance(ends, bool) else None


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
        self.halted: str | None = None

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
            if isinstance(stop, Halted):
                self.halted = self.halted or str(stop)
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


def ready(send: Send) -> None:
    """Let a deployment prove, before a position is marked, that it can be asked."""
    prepare = getattr(send, "ready", None)
    if prepare is not None:
        prepare()


def captures(out: Path) -> dict[str, str]:
    """The digest of every capture file of a folder: the registered first requests, the markers
    and the saved calls."""
    files = [p for p in out.iterdir() if _CAPTURE.fullmatch(p.name) and p.is_file()]
    return {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}


def bind(out: Path) -> str:
    """Record the digest of every capture file. A file recorded before must be unchanged. Gives
    the digest of the record."""
    file = out / BOUND
    now = captures(out)
    if file.exists():
        before = _load(file)
        require(all(now.get(name) == digest for name, digest in before.items()))
    raw = json.dumps(now, ensure_ascii=True, sort_keys=True, indent=0) + "\n"
    part = out / (BOUND + ".part")
    with part.open("w", encoding="utf-8", newline="\n") as log:
        log.write(raw)
        log.flush()
        os.fsync(log.fileno())
    os.replace(part, file)
    return _sha(raw)


def bound(out: Path) -> str:
    """Require that the capture files are exactly the recorded ones, unchanged. Gives the
    digest of the record."""
    raw = (out / BOUND).read_text(encoding="utf-8")
    if json.loads(raw) != captures(out):
        raise ValueError("The capture files differ from their recorded digests")
    return _sha(raw)


def _save(path: Path, record: dict) -> None:
    with path.open("x", encoding="utf-8", newline="\n") as log:
        log.write(json.dumps(record, ensure_ascii=True, sort_keys=True, allow_nan=False) + "\n")
        log.flush()
        os.fsync(log.fileno())


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))
