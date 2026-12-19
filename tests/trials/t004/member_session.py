"""Resolve each session in the API process. The gateway receives only non-bearer IDs."""

from __future__ import annotations

import asyncio
import json
import os
import subprocess
from collections.abc import Awaitable, Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from uuid import UUID

from starlette.requests import Request
from tests.conftest import Browser

from app.auth import CSRF_HEADER, SESSION_COOKIE, _resolve, require_csrf
from app.utilities.problems import ProblemError
from app.utilities.session_tokens import is_well_formed, tokens_equal


async def identity(source: Browser | Request) -> tuple[str, str, str] | None:
    if isinstance(source, Request):
        if any(
            len(source.headers.getlist(name)) != 1 for name in ("origin", CSRF_HEADER, "cookie")
        ):
            return None
        # A cookie map would silently keep just one value if the same name appeared twice.
        names = [part.partition("=")[0].strip() for part in source.headers["cookie"].split(";")]
        if names.count(SESSION_COOKIE) != 1:
            return None
        token = source.cookies.get(SESSION_COOKIE)
    else:
        token = source.cookie()
    if not token or not is_well_formed(token):
        return None
    live = await _resolve(token)
    if (
        live is None
        or live.is_platform
        or live.support_tenant_id is not None
        or live.acting_tenant_id is not None
        or live.must_change_password
        or live.user_id is None
        or live.tenant_id is None
    ):
        return None
    if isinstance(source, Request):
        try:
            require_csrf(source, live.csrf_token)
        except ProblemError as exc:
            if exc.code != "csrf_failed":
                raise
            return None
    elif not tokens_equal(source.csrf, live.csrf_token):
        return None
    return str(live.user_id), str(live.tenant_id), str(live.session_id)


@contextmanager
def gateway(
    journal: Path, organization_id: str, person_id: UUID
) -> Iterator[Callable[[str, Browser | Request], Awaitable[str]]]:
    """The API and gateway each install their own 'app' package. Keep them separate."""
    script = Path(__file__).with_name("gateway_trial.py").resolve()
    root = script.parents[3] / "apps/gateway"
    python = root / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    args = [
        str(python),
        "-I",
        "-B",
        "-u",
        str(script),
        str(journal),
        str(UUID(organization_id)),
        str(person_id),
    ]
    keep = {"SYSTEMROOT", "WINDIR", "TEMP", "TMP", "PATH"}
    with subprocess.Popen(
        args,
        cwd=root,
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        env={k: v for k, v in os.environ.items() if k.upper() in keep},
        encoding="utf-8",
        creationflags=subprocess.CREATE_NO_WINDOW if os.name == "nt" else 0,
    ) as worker:
        reader, writer = worker.stdout, worker.stdin
        assert reader and writer

        async def send(command: str, source: Browser | Request) -> str:
            if command not in {
                "begin",
                "other_client",
                "wider_scope",
                "approve",
                "refuse",
                "revoke",
            }:
                raise ValueError("Unknown trial command")
            print(command, file=writer, flush=True)
            # Windows runs the API on a selector loop for psycopg. Read pipes off that loop.
            for checks in range(3):
                answer = await asyncio.wait_for(asyncio.to_thread(reader.readline), timeout=30)
                if answer == "session\n":
                    print(json.dumps(await identity(source)), file=writer, flush=True)
                elif answer.strip() in {"blocked", "prompt", "revoked", "verified", "refused"}:
                    if answer.strip() in {"verified", "refused"}:
                        assert checks == 2  # Before and after the write.
                    if command in {"begin", "other_client", "wider_scope"}:
                        assert checks == 1  # The request reached consent policy.
                    return answer.strip()
                else:
                    raise RuntimeError("Unexpected gateway trial response")
            raise RuntimeError("Too many session checks")

        try:
            yield send
        finally:
            writer.close()
            try:
                worker.wait(timeout=5)
            except subprocess.TimeoutExpired:
                worker.kill()
                worker.wait()
        if worker.returncode:
            raise RuntimeError("Gateway trial exited abnormally")
