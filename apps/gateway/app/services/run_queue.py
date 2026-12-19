"""Runs of agents started by a task: queued, taken by a worker, run once, or cancelled first.

The product runs agent runs as durable jobs in the worker. The early gateway of trial T-004
keeps them in process memory, with one in-process worker that the application starts and stops.
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any, Literal

from app.models.agents.ontaix_agent import OntaixAgent
from app.models.auth.caller import Caller

logger = logging.getLogger(__name__)

RunStatus = Literal["queued", "running", "succeeded", "failed", "cancelled"]

_IDLE_POLL_SECONDS = 0.05


@dataclass
class AgentRun:
    """One run of an agent of Ontaix, started by one task."""

    run_id: str
    agent: OntaixAgent
    effective_caller: Caller
    text: str
    sender_agent_id: str
    chain: tuple[str, ...]
    status: RunStatus = "queued"
    output_text: str | None = None
    output_data: dict[str, Any] | None = None
    reason: str | None = None
    finished: asyncio.Event = field(default_factory=asyncio.Event)


RunBody = Callable[[AgentRun], Awaitable[None]]


class RunQueue:
    """Queued runs and one worker that takes them in order."""

    def __init__(self, body: RunBody) -> None:
        self._body = body
        self._runs: dict[str, AgentRun] = {}
        self._queue: asyncio.Queue[AgentRun] | None = None
        self.worker_enabled = True

    def submit(self, run: AgentRun) -> None:
        """Queue a run. Its identifier is the identifier of the task that started it."""
        if run.run_id in self._runs:
            raise ValueError("a run already exists for this task")
        self._runs[run.run_id] = run
        self._pending().put_nowait(run)

    def get(self, run_id: str) -> AgentRun | None:
        """The run of a task, or None."""
        return self._runs.get(run_id)

    def cancel(self, run_id: str) -> bool:
        """Cancel a run that has not finished. Return False when there is nothing to cancel."""
        run = self._runs.get(run_id)
        if run is None or run.status in ("succeeded", "failed", "cancelled"):
            return False
        run.status = "cancelled"
        run.finished.set()
        logger.info("run cancelled: run=%s", run_id)
        return True

    async def work(self) -> None:
        """Take queued runs one by one, for as long as the application runs."""
        queue = self._pending()
        while True:
            run = await queue.get()
            while not self.worker_enabled and run.status == "queued":
                await asyncio.sleep(_IDLE_POLL_SECONDS)
            if run.status != "queued":
                continue
            run.status = "running"
            try:
                await self._body(run)
            except Exception:
                logger.exception("run failed: run=%s", run.run_id)
                run.status, run.reason = "failed", "unavailable"
            if run.status == "running":
                run.status = "failed" if run.reason else "succeeded"
            run.finished.set()

    def _pending(self) -> asyncio.Queue[AgentRun]:
        if self._queue is None:
            self._queue = asyncio.Queue()
        return self._queue
