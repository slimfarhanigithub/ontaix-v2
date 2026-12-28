"""The model call of the drafting route: saved replies first, the live deployment only on request.

Every reply is kept in one JSON-lines file under a digest of its request, without any header, so
a request is sent at most once and every measurement and test replays offline. `Saved` serves
only what the file holds. `Live` serves the file and calls the deployment for a request the file
does not hold, within a spending cap computed from the token counts of the saved replies.

The access token is read from the signed-in command line in memory and is never written, logged
or returned.
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import threading
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

REPLIES = Path(__file__).with_name("span_draft_replies.jsonl")
ENDPOINT = "https://ais-ontaix-dev-frc-02a13.cognitiveservices.azure.com/openai/v1/chat/completions"
DEPLOYMENT = "gpt-6-sol"
RESOURCE = "https://cognitiveservices.azure.com"
EUR_PER_INPUT_TOKEN = 2.19 / 1_000_000
EUR_PER_OUTPUT_TOKEN = 10.94 / 1_000_000
CAP_EUR = 40.0
ATTEMPTS = 2
TOKEN_SECONDS = 1800

# A model call: the request body in, the reply body out, or None where no reply is to be had.
Model = Callable[[dict], dict | None]


class BudgetReached(RuntimeError):
    """The spending cap leaves no room for another call."""


def digest(body: dict) -> str:
    """The key of a request: a digest of its canonical JSON text."""
    text = json.dumps(body, ensure_ascii=True, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def text(reply: dict | None) -> str | None:
    """The content of a completed reply, or None."""
    try:
        choice = reply["choices"][0]  # type: ignore[index]
        content = choice["message"]["content"]
    except (KeyError, IndexError, TypeError):
        return None
    return content if isinstance(content, str) else None


def cost(reply: dict) -> float:
    """What one reply cost in euros, from its reported token counts."""
    usage = reply.get("usage") or {}
    return (
        int(usage.get("prompt_tokens") or 0) * EUR_PER_INPUT_TOKEN
        + int(usage.get("completion_tokens") or 0) * EUR_PER_OUTPUT_TOKEN
    )


class Saved:
    """The saved replies of one file. Calling it with a request gives its reply or None."""

    def __init__(self, path: Path = REPLIES):
        self.path = path
        self.lock = threading.Lock()
        self.entries: dict[str, dict] = {}
        if path.exists():
            with path.open(encoding="utf-8") as lines:
                for line in lines:
                    if line.strip():
                        entry = json.loads(line)
                        self.entries[entry["key"]] = entry

    def __call__(self, body: dict) -> dict | None:
        entry = self.entries.get(digest(body))
        return entry["reply"] if entry else None

    def seconds(self, body: dict) -> float | None:
        entry = self.entries.get(digest(body))
        return entry["seconds"] if entry else None

    def spent(self) -> float:
        with self.lock:
            return sum(cost(e["reply"]) for e in self.entries.values())

    def keep(self, body: dict, reply: dict, seconds: float) -> None:
        key = digest(body)
        entry = dict(key=key, seconds=round(seconds, 3), reply=reply)
        with self.lock:
            self.entries[key] = entry
            with self.path.open("a", encoding="utf-8") as out:
                out.write(json.dumps(entry, ensure_ascii=True, sort_keys=True) + "\n")


class Live:
    """The saved replies, and the deployment for a request they do not hold."""

    def __init__(self, saved: Saved | None = None, cap: float = CAP_EUR):
        self.saved = saved or Saved()
        self.cap = cap
        self.lock = threading.Lock()
        self.token = ""
        self.token_time = 0.0
        self.refused: set[str] = set()

    def __call__(self, body: dict) -> dict | None:
        found = self.saved(body)
        if found is not None:
            return found
        if self.saved.spent() >= self.cap:
            raise BudgetReached(f"{self.saved.spent():.2f} of {self.cap:.2f} euros spent")
        started = time.monotonic()
        reply = self._send(body)
        if reply is not None:
            self.saved.keep(body, reply, time.monotonic() - started)
        return reply

    def _send(self, body: dict) -> dict | None:
        sent = {k: v for k, v in body.items() if k not in self.refused}
        for attempt in range(ATTEMPTS):
            request = urllib.request.Request(
                ENDPOINT,
                data=json.dumps(sent).encode("utf-8"),
                headers={"Content-Type": "application/json", "Authorization": "Bearer " + self._token()},
                method="POST",
            )
            try:
                with urllib.request.urlopen(request, timeout=180) as response:
                    return json.loads(response.read().decode("utf-8"))
            except urllib.error.HTTPError as error:
                detail = error.read().decode("utf-8", "replace")[:300]
                if error.code == 429 or error.code >= 500:
                    if attempt + 1 < ATTEMPTS:
                        time.sleep(4)
                    continue
                if error.code == 401 and attempt + 1 < ATTEMPTS:
                    self.token = ""
                    continue
                raise RuntimeError(f"The deployment refused the request: {error.code} {detail}") from None
            except (urllib.error.URLError, TimeoutError):
                if attempt + 1 < ATTEMPTS:
                    time.sleep(4)
        return None

    def _token(self) -> str:
        with self.lock:
            if not self.token or time.monotonic() - self.token_time > TOKEN_SECONDS:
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
                    raise RuntimeError("No access token from the signed-in command line")
                self.token = done.stdout.strip()
                self.token_time = time.monotonic()
            return self.token
