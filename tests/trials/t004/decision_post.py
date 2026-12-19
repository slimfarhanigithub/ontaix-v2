"""A single pending choice inside the T-004 ASGI test. No server listens for requests."""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import UUID, uuid4

import httpx
from member_session import gateway, identity
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import Response
from starlette.routing import Route
from tests.conftest import TEST_ORIGIN, Browser

PROMPT_HEADER = "X-Trial-Prompt"


@asynccontextmanager
async def decision_post(
    journal: Path, organization_id: str, person_id: UUID, browser: Browser
) -> AsyncIterator[tuple[httpx.AsyncClient, str]]:
    """Bind one test application and gateway worker to one member's pending request."""
    with gateway(journal, organization_id, person_id) as send:
        original = await identity(browser)
        assert original is not None
        opened = await send("begin", browser)
        assert opened == "prompt"
        # This local correlation ID cannot authorize a decision. The handle stays in the worker.
        prompt = str(uuid4())
        lock = asyncio.Lock()

        async def decide(request: Request) -> Response:
            if request.headers.getlist(PROMPT_HEADER) != [prompt]:
                return Response(status_code=403)
            if request.url.query or request.headers.getlist("content-type") != ["application/json"]:
                return Response(status_code=400)
            choice = (await request.body()).strip(b" \t\n\r")
            if choice not in (b"true", b"false"):
                return Response(status_code=400)
            # One exchange at a time on the pipe. Reject invalid requests before consuming
            # the handle. The gateway rechecks the request on either side of the write.
            async with lock:
                if await identity(request) != original:
                    return Response(status_code=403)
                approved = choice == b"true"
                outcome = await send("approve" if approved else "refuse", request)
                if outcome == "blocked":
                    return Response(status_code=403)
                assert outcome == ("verified" if approved else "refused")
                return Response(status_code=204)

        app = Starlette(routes=[Route("/trial/decision", decide, methods=["POST"])])
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app), base_url=TEST_ORIGIN, trust_env=False
        ) as client:
            yield client, prompt
