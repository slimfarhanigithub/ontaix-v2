"""Private, one-slot CPU inference on pinned local trial artifacts. No external API."""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import socket
import subprocess
import time
from contextlib import contextmanager
from http.client import HTTPConnection
from pathlib import Path

from ontaix_engine.provider_json import decode_response
from trial.postgres_load import _check

MODEL = "qwen2.5-coder-1.5b-instruct-q4_k_m.gguf"
MODEL_SHA = "cc324af070c2ecbfd324a30884d2f951a7ff756aba85cb811a6ec436933bb046"
RUNTIME = "llama-b13565-bin-win-cpu-x64.zip"
RUNTIME_SHA = "b04710b727a01a358d53fe5acc00db001967b2bc3db7b7821a4fac5e297c39ef"


STRONG = "Qwen3-4B-Instruct-2507-Q4_K_M.gguf"
STRONG_SHA = "3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597"


CHALLENGER = "Qwen3.5-9B-Q4_K_M.gguf"
CHALLENGER_SHA = "03b74727a860a56338e042c4420bb3f04b2fec5734175f4cb9fa853daf52b7e8"


def weights(*, strong: bool = False, challenger: bool = False) -> tuple[str, str]:
    if type(strong) is not bool or type(challenger) is not bool or strong and challenger:
        raise ValueError("Choose exactly one model profile")
    if challenger:
        return CHALLENGER, CHALLENGER_SHA
    return (STRONG, STRONG_SHA) if strong else (MODEL, MODEL_SHA)


def verify(home: Path, *, strong: bool = False, challenger: bool = False):
    from zipfile import ZipFile

    model = weights(strong=strong, challenger=challenger)
    for name, pin in (model, (RUNTIME, RUNTIME_SHA)):
        with (home / name).open("rb") as stream:
            _check(hashlib.file_digest(stream, "sha256").hexdigest() == pin)
    with ZipFile(home / RUNTIME) as source:
        for path in (home / "bin").iterdir():
            _check(path.is_file() and path.read_bytes() == source.read(path.name))


@contextmanager
def local_model(home: Path, *, strong: bool = False, challenger: bool = False):
    home = home.resolve()
    verify(home, strong=strong, challenger=challenger)
    model, _ = weights(strong=strong, challenger=challenger)
    host = "127.0.0.1"
    with socket.socket() as sock:
        sock.bind((host, 0))
        port = sock.getsockname()[1]
    command = [
        str(home / "bin" / "llama-server.exe"),
        "--host",
        host,
        "--port",
        str(port),
        "--offline",
        "--no-webui",
        "--no-cache-prompt",
        "--no-context-shift",
        "-m",
        str(home / model),
        "-ngl",
        "0",
        "-t",
        "4",
        "-tb",
        "4",
        "-np",
        "1",
        "-c",
        "8192",
        "--alias",
        "local",
        "--log-disable",
    ]
    if challenger:
        command.extend(["--chat-template-kwargs", json.dumps({"enable_thinking": False})])
    env = {
        k: v for k, v in os.environ.items() if k.upper() in {"PATH", "SYSTEMROOT", "WINDIR", "TEMP", "TMP"}
    }
    token = secrets.token_urlsafe(32)
    env.update(LLAMA_API_KEY=token, USERPROFILE=str(home), HOME=str(home))
    process = subprocess.Popen(
        command,
        env=env,
        cwd=home / "bin",
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )

    def request(path: str, payload: dict | None = None, *, auth: bool = True):
        conn = HTTPConnection(host, port, timeout=240)
        headers = {"Content-Type": "application/json"}
        if auth:
            headers["Authorization"] = "Bearer " + token
        try:
            conn.request(
                "GET" if payload is None else "POST",
                path,
                body=None if payload is None else json.dumps(payload).encode(),
                headers=headers,
            )
            response = conn.getresponse()
            data = response.read(1024 * 1024)
            return response.status, data
        finally:
            conn.close()

    def generate(messages: list[dict], *, response_schema: dict | None = None):
        body: dict = dict(
            messages=messages,
            model="local",
            temperature=0,
            seed=42,
            stream=False,
            max_tokens=512,
            cache_prompt=False,
        )
        if strong or challenger:
            body["stop"] = ["\nSQLResult:"]
        if response_schema is not None:
            body["response_format"] = dict(type="json_schema", schema=response_schema)
        start = time.perf_counter_ns()
        status, data = request("/v1/chat/completions", body)
        elapsed = time.perf_counter_ns() - start
        _check(status == 200)
        reply = decode_response(data.decode("utf-8"))
        _check(len(reply["choices"]) == 1)
        return reply, elapsed

    try:
        for _ in range(240):
            if process.poll() is not None:
                raise RuntimeError(f"Local runtime exited {process.returncode}")
            try:
                status, _ = request("/health")
                if status == 200:
                    break
            except ConnectionError:
                pass
            time.sleep(0.25)
        else:
            raise TimeoutError("Local runtime did not start")
        _check(request("/v1/models", auth=False)[0] == 401 and request("/v1/models")[0] == 200)
        yield generate
    finally:
        if process.poll() is None:
            process.terminate()
        try:
            process.wait(timeout=10)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
