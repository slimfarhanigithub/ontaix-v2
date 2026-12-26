"""Model proxy of trial T-001: one OpenAI-compatible address for the engine's four model roles.

Routes:

- ``/reasoning/v1/...``, ``/nonreasoning/v1/...`` (the engine) and ``/native/v1/...`` (the native
  engine) go to the Azure OpenAI v1 endpoint with an
  Entra ID bearer token read from a file (the endpoint takes no key). The model name loses a
  provider prefix (``azure/``), ``max_tokens`` becomes ``max_completion_tokens`` and fields that
  only NVIDIA endpoints know are dropped.
- ``/embed/v1/embeddings`` goes to a local text-embeddings-inference server, without the NVIDIA
  fields (``input_type``, ``truncate``, ``modality``).
- ``/rerank/rerank`` takes the Cohere-style body the engine sends (``query``, ``documents``) and
  answers it from a local text-embeddings-inference reranker (``query``, ``texts``).

Every model call is written to a JSON lines file with its token usage and its cost in EUR, and the
proxy refuses chat calls once the spend of the file reaches ``T001_BUDGET_EUR``. Standard library
only, so the image is the plain Python image.
"""

from __future__ import annotations

import json
import logging
import os
import threading
import time
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

logger = logging.getLogger("model_proxy")

AZURE_BASE = os.environ["T001_AZURE_OPENAI_BASE"].rstrip("/")
AZURE_DEPLOYMENT = os.environ["T001_AZURE_DEPLOYMENT"]
TOKEN_FILE = os.environ.get("T001_TOKEN_FILE", "/run/secrets/aoai_token")
EMBED_BASE = os.environ["T001_EMBED_BASE"].rstrip("/")
RERANK_BASE = os.environ["T001_RERANK_BASE"].rstrip("/")
USAGE_FILE = os.environ.get("T001_USAGE_FILE", "/logs/usage.jsonl")
BUDGET_EUR = float(os.environ.get("T001_BUDGET_EUR", "50"))
RUN_LABEL_FILE = os.environ.get("T001_RUN_LABEL_FILE", "/logs/run_label")
TRINO_EVENTS_FILE = os.environ.get("T001_TRINO_EVENTS_FILE", "/logs/trino_queries.jsonl")

# EUR per million tokens, gpt-6-sol Data Zone Standard (EU), Azure Retail Prices API, 2026-12-17.
PRICE_INPUT = 2.187685
PRICE_CACHED_INPUT = 0.218769
PRICE_OUTPUT = 10.938426

NVIDIA_ONLY_FIELDS = (
    "guided_json",
    "chat_template_kwargs",
    "nvext",
    "guided_choice",
    "guided_regex",
)
EMBED_EXTRA_FIELDS = ("input_type", "truncate", "modality", "encoding_format", "dimensions", "user")
MAX_429_RETRIES = 8
UPSTREAM_TIMEOUT_S = 300

_lock = threading.Lock()
_spent_eur = 0.0


class ProxyHandler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def do_GET(self) -> None:
        if self.path in ("/health", "/healthz"):
            self._reply(200, {"status": "ok", "spent_eur": round(_spent_eur, 4)})
            return
        self._reply(404, {"error": "not found"})

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length else b"{}"
        try:
            body = json.loads(raw)
        except json.JSONDecodeError:
            self._reply(400, {"error": "body is not JSON"})
            return
        if self.path.startswith(("/reasoning/v1/", "/nonreasoning/v1/", "/native/v1/")):
            role, _, rest = self.path.lstrip("/").partition("/v1/")
            self._chat(role, rest, body)
        elif self.path.startswith("/embed/"):
            self._embed(body)
        elif self.path.startswith("/rerank/"):
            self._rerank(body)
        elif self.path.startswith("/trino-events"):
            _record_trino_event(body)
            self._reply(200, {})
        else:
            self._reply(404, {"error": f"no route for {self.path}"})

    def log_message(self, format: str, *args: object) -> None:
        logger.info("%s %s", self.address_string(), format % args)

    def _chat(self, role: str, rest: str, body: dict) -> None:
        if _spent_eur >= BUDGET_EUR:
            self._reply(
                429,
                {
                    "error": {
                        "message": f"trial budget of EUR {BUDGET_EUR} reached",
                        "code": "budget",
                    }
                },
            )
            return
        body["model"] = AZURE_DEPLOYMENT
        if "max_tokens" in body:
            body["max_completion_tokens"] = body.pop("max_tokens")
        for field in NVIDIA_ONLY_FIELDS:
            body.pop(field, None)
        body.pop("temperature", None)
        if body.get("tools"):
            # gpt-6-sol refuses function tools with reasoning on /v1/chat/completions ("set
            # reasoning_effort to 'none'"); the engine's answering agent calls tools on that route.
            body["reasoning_effort"] = "none"
        url = f"{AZURE_BASE}/{rest}"
        started = time.monotonic()
        status, payload, retries = 0, b"", 0
        for attempt in range(MAX_429_RETRIES + 1):
            status, payload, headers = _post(url, body, {"Authorization": f"Bearer {_token()}"})
            if status != 429 or attempt == MAX_429_RETRIES:
                break
            retries += 1
            wait = float(headers.get("Retry-After") or 0) or min(60.0, 2.0 * 2**attempt)
            time.sleep(wait)
        _record_chat(role, status, payload, time.monotonic() - started, retries)
        self._send(status, payload)

    def _embed(self, body: dict) -> None:
        for field in EMBED_EXTRA_FIELDS:
            body.pop(field, None)
        status, payload, _ = _post(f"{EMBED_BASE}/v1/embeddings", body, {})
        _record({"kind": "embed", "status": status, "inputs": len(body.get("input") or [])})
        self._send(status, payload)

    def _rerank(self, body: dict) -> None:
        documents = body.get("documents") or []
        texts = [d if isinstance(d, str) else (d.get("text") or "") for d in documents]
        if not texts:
            self._reply(200, {"results": []})
            return
        status, payload, _ = _post(
            f"{RERANK_BASE}/rerank",
            {"query": body.get("query") or "", "texts": texts, "truncate": True},
            {},
        )
        _record({"kind": "rerank", "status": status, "documents": len(texts)})
        if status != 200:
            self._send(status, payload)
            return
        ranked = json.loads(payload)
        self._reply(200, {"results": [{"index": r["index"], "relevance_score": r["score"]} for r in ranked]})

    def _reply(self, status: int, obj: dict) -> None:
        self._send(status, json.dumps(obj).encode())

    def _send(self, status: int, payload: bytes) -> None:
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    _load_spent()
    server = ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("T001_PROXY_PORT", "8000"))), ProxyHandler)
    logger.info("model proxy listening; spent so far EUR %.4f of %.2f", _spent_eur, BUDGET_EUR)
    server.serve_forever()


def _token() -> str:
    with open(TOKEN_FILE, encoding="utf-8") as handle:
        return handle.read().strip()


def _post(url: str, body: dict, headers: dict[str, str]) -> tuple[int, bytes, dict[str, str]]:
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        method="POST",
        headers={"Content-Type": "application/json", **headers},
    )
    try:
        with urllib.request.urlopen(request, timeout=UPSTREAM_TIMEOUT_S) as response:
            return response.status, response.read(), dict(response.headers)
    except urllib.error.HTTPError as error:
        return error.code, error.read(), dict(error.headers or {})
    except (urllib.error.URLError, TimeoutError) as error:
        return (
            504,
            json.dumps({"error": {"message": f"upstream unreachable: {error}"}}).encode(),
            {},
        )


def _record_chat(role: str, status: int, payload: bytes, seconds: float, retries: int) -> None:
    usage: dict = {}
    if status == 200:
        try:
            usage = json.loads(payload).get("usage") or {}
        except json.JSONDecodeError:
            usage = {}
    prompt = int(usage.get("prompt_tokens") or 0)
    cached = int((usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0)
    completion = int(usage.get("completion_tokens") or 0)
    reasoning = int((usage.get("completion_tokens_details") or {}).get("reasoning_tokens") or 0)
    cost = ((prompt - cached) * PRICE_INPUT + cached * PRICE_CACHED_INPUT + completion * PRICE_OUTPUT) / 1e6
    entry = {
        "kind": "chat",
        "role": role,
        "status": status,
        "prompt_tokens": prompt,
        "cached_tokens": cached,
        "completion_tokens": completion,
        "reasoning_tokens": reasoning,
        "eur": round(cost, 6),
        "seconds": round(seconds, 2),
        "retries_429": retries,
    }
    if status != 200:
        entry["error"] = payload[:300].decode(errors="replace")
    _record(entry, cost)


def _record_trino_event(event: dict) -> None:
    """Keep the fields of a Trino query-completed event that measure the load on a data source."""
    metadata = event.get("metadata") or {}
    context = event.get("context") or {}
    statistics = event.get("statistics") or {}
    io = event.get("ioMetadata") or {}
    entry = {
        "query_id": metadata.get("queryId"),
        "state": metadata.get("queryState"),
        "user": context.get("user"),
        "source": context.get("source"),
        "catalogs": sorted({i.get("catalogName") for i in io.get("inputs") or [] if i.get("catalogName")}),
        "query": metadata.get("query"),
        "create_time": event.get("createTime"),
        "execution_start_time": event.get("executionStartTime"),
        "resource_group": context.get("resourceGroupId"),
        "end_time": event.get("endTime"),
        "wall_time": statistics.get("wallTime"),
        "queued_time": statistics.get("queuedTime"),
        "physical_input_rows": statistics.get("physicalInputRows"),
        "output_rows": statistics.get("outputRows"),
        "failure": (event.get("failureInfo") or {}).get("errorCode", {}).get("name"),
        "run": _run_label(),
    }
    with _lock, open(TRINO_EVENTS_FILE, "a", encoding="utf-8") as handle:
        handle.write(json.dumps(entry) + "\n")


def _record(entry: dict, cost: float = 0.0) -> None:
    global _spent_eur
    entry["at"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    entry["run"] = _run_label()
    with _lock:
        _spent_eur += cost
        with open(USAGE_FILE, "a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry) + "\n")


def _run_label() -> str:
    try:
        with open(RUN_LABEL_FILE, encoding="utf-8") as handle:
            return handle.read().strip()
    except OSError:
        return ""


def _load_spent() -> None:
    global _spent_eur
    try:
        with open(USAGE_FILE, encoding="utf-8") as handle:
            _spent_eur = sum(json.loads(line).get("eur", 0.0) for line in handle if line.strip())
    except FileNotFoundError:
        _spent_eur = 0.0


if __name__ == "__main__":
    main()
