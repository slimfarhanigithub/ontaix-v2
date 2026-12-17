"""The body of a run of the trial's agent of Ontaix. No language model takes part.

The agent searches the concepts its effective access allows for the text of the task, through
the same tool service and contract check as every MCP call, and answers with what it found.
"""

from __future__ import annotations

import logging

from app.services.run_queue import AgentRun
from app.services.tool_service import ToolService

logger = logging.getLogger(__name__)

_SEARCH_LIMIT = 5


class OntaixAgentRunner:
    """Runs one task: one `search_concepts` call under the effective access, then an answer."""

    def __init__(self, tools: ToolService) -> None:
        self._tools = tools

    async def __call__(self, run: AgentRun) -> None:
        outcome = await self._tools.call(
            run.effective_caller,
            "search_concepts",
            {"query": run.text.strip(), "limit": _SEARCH_LIMIT},
        )
        if run.status == "cancelled":
            return
        if outcome.is_refusal:
            run.reason = str(outcome.structured["reason"])
            run.output_text = str(outcome.structured["message"])
            return
        labels = [concept["label"] for concept in outcome.structured["concepts"]]
        run.output_text = (
            "Concepts found: " + ", ".join(labels) if labels else "No concept matches the task."
        )
        run.output_data = outcome.structured
