"""The A2A side of the outside agent of trial T-004, an agent built elsewhere.

It serves A2A 1.0 over JSON-RPC with the A2A Python SDK (Apache-2.0) and answers with a Pydantic
AI agent (MIT) whose model is scripted, so no language model takes part. It asks for an API key
in a header, as its card says. A task that names no record waits for input; a task that names
one is answered.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from a2a.helpers.proto_helpers import new_task_from_user_message, new_text_part
from a2a.server.agent_execution.agent_executor import AgentExecutor
from a2a.server.agent_execution.context import RequestContext
from a2a.server.events.event_queue_v2 import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.request_handlers.response_helpers import agent_card_to_dict
from a2a.server.routes.jsonrpc_routes import create_jsonrpc_routes
from a2a.server.tasks.inmemory_task_store import InMemoryTaskStore
from a2a.server.tasks.task_updater import TaskUpdater
from a2a.types import (
    AgentCapabilities,
    AgentCard,
    AgentInterface,
    AgentSkill,
    APIKeySecurityScheme,
    SecurityRequirement,
    SecurityScheme,
    StringList,
)
from google.protobuf.json_format import MessageToDict
from pydantic_ai import Agent
from pydantic_ai.messages import ModelMessage, ModelRequest, ModelResponse, TextPart, UserPromptPart
from pydantic_ai.models.function import AgentInfo, FunctionModel
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.responses import JSONResponse, Response
from starlette.routing import Route
from starlette.types import ASGIApp, Receive, Scope, Send

API_KEY_HEADER = "X-Api-Key"
RPC_PATH = "/a2a"
_RECORD = re.compile(r"\brecord\s+([A-Za-z0-9-]+)")


@dataclass
class OutsideAgentState:
    """What the trial can observe and change on the outside agent."""

    api_key: str
    skills: list[str] = field(default_factory=lambda: ["Draft a payment reminder"])
    received_texts: list[str] = field(default_factory=list)
    received_metadata: list[dict[str, object]] = field(default_factory=list)


def build_outside_agent_app(base_url: str, state: OutsideAgentState) -> Starlette:
    """The outside agent's A2A server: its card, and its JSON-RPC endpoint behind its API key."""
    handler = DefaultRequestHandler(
        agent_executor=_ReminderExecutor(state),
        task_store=InMemoryTaskStore(),
        agent_card=_card(base_url, state),
    )
    rpc = Starlette(routes=create_jsonrpc_routes(handler, rpc_url=RPC_PATH))

    async def card(_: Request) -> Response:
        return JSONResponse(agent_card_to_dict(_card(base_url, state)))

    return Starlette(
        routes=[
            Route("/.well-known/agent-card.json", card, methods=["GET"]),
            Route(RPC_PATH, _ApiKeyGuard(rpc, state), methods=["POST"]),
        ]
    )


def reminder_agent() -> Agent[None, str]:
    """The Pydantic AI agent of the outside platform, with a scripted model."""

    def respond(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        prompt = next(
            str(part.content)
            for message in messages
            if isinstance(message, ModelRequest)
            for part in message.parts
            if isinstance(part, UserPromptPart)
        )
        match = _RECORD.search(prompt)
        record = match.group(1) if match else "unknown"
        return ModelResponse(parts=[TextPart(f"Reminder drafted for record {record}.")])

    return Agent(FunctionModel(respond, model_name="t004-outside-scripted"), name="t004-reminders")


class _ApiKeyGuard:
    """Lets a request through only with the agent's API key in its header."""

    def __init__(self, app: ASGIApp, state: OutsideAgentState) -> None:
        self._app = app
        self._state = state

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        headers = dict(scope.get("headers") or [])
        if headers.get(API_KEY_HEADER.lower().encode()) != self._state.api_key.encode():
            await JSONResponse({"error": "unauthorized"}, status_code=401)(scope, receive, send)
            return
        await self._app(scope, receive, send)


class _ReminderExecutor(AgentExecutor):
    def __init__(self, state: OutsideAgentState) -> None:
        self._state = state
        self._agent = reminder_agent()

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        message = context.message
        if message is None:
            raise ValueError("a task carries a message")
        task = context.current_task or new_task_from_user_message(message)
        if context.current_task is None:
            await event_queue.enqueue_event(task)
        updater = TaskUpdater(event_queue, task.id, task.context_id)
        text = context.get_user_input()
        self._state.received_texts.append(text)
        self._state.received_metadata.append(MessageToDict(message.metadata))
        if not _RECORD.search(text):
            question = updater.new_agent_message([new_text_part("Which record?")])
            await updater.requires_input(question)
            return
        result = await self._agent.run(text)
        await updater.add_artifact([new_text_part(result.output)], name="reminder")
        await updater.complete()

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        updater = TaskUpdater(event_queue, context.task_id or "", context.context_id or "")
        await updater.cancel()


def _card(base_url: str, state: OutsideAgentState) -> AgentCard:
    return AgentCard(
        name="Payment reminders",
        description="Drafts payment reminders for a record.",
        version="0.1.0",
        supported_interfaces=[
            AgentInterface(
                url=f"{base_url}{RPC_PATH}", protocol_binding="JSONRPC", protocol_version="1.0"
            )
        ],
        capabilities=AgentCapabilities(streaming=False, push_notifications=False),
        security_schemes={
            "apiKey": SecurityScheme(
                api_key_security_scheme=APIKeySecurityScheme(location="header", name=API_KEY_HEADER)
            )
        },
        security_requirements=[SecurityRequirement(schemes={"apiKey": StringList(list=[])})],
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        skills=[
            AgentSkill(id=f"skill-{index}", name=name, description=name, tags=["reminders"])
            for index, name in enumerate(state.skills)
        ],
    )
