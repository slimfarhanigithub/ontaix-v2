"""The A2A door of one agent of Ontaix: JSON-RPC 1.0, the earlier wire format 0.3, its card.

A task enters with the gateway token of its sender. The sender's contract must name this agent;
the chain of agents must not hold it and stays at most three deep. One task is one run, queued
for the worker, whose tool calls use only what both contracts allow.
"""

from __future__ import annotations

import logging
from typing import Any
from urllib.parse import urlsplit

from a2a.helpers.proto_helpers import new_data_part, new_task_from_user_message, new_text_part
from a2a.server.agent_execution.agent_executor import AgentExecutor
from a2a.server.agent_execution.context import RequestContext
from a2a.server.events.event_queue_v2 import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.request_handlers.response_helpers import agent_card_to_dict
from a2a.server.routes.common import DefaultServerCallContextBuilder
from a2a.server.routes.jsonrpc_routes import create_jsonrpc_routes
from a2a.server.tasks.inmemory_task_store import InMemoryTaskStore
from a2a.server.tasks.task_updater import TaskUpdater
from a2a.types import (
    AgentCapabilities,
    AgentCard,
    AgentInterface,
    AgentSkill,
    AuthorizationCodeOAuthFlow,
    ClientCredentialsOAuthFlow,
    OAuth2SecurityScheme,
    OAuthFlows,
    SecurityRequirement,
    SecurityScheme,
    StringList,
)
from google.protobuf.json_format import MessageToDict
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.types import ASGIApp

from app.models.agents.ontaix_agent import OntaixAgent
from app.models.auth.caller import Caller
from app.repositories.client_repository import ClientRepository
from app.repositories.task_chain_repository import ChainRefused, TaskChainRepository
from app.services.bearer_guard import access_token_of, caller_of
from app.services.run_queue import AgentRun, RunQueue

logger = logging.getLogger(__name__)

A2A_BASE_PATH = "/a2a/v1/agents"
CARD_PATH = "/.well-known/agent-card.json"
EARLIER_CARD_PATH = "/.well-known/agent.json"

_SECURITY_SCHEME = "ontaixGateway"
# The card format requires a scope map. One scope names the gateway; the contract of the
# caller, not the scope, decides what a call may do.
_SCOPES = {"gateway": "Calls through the Ontaix gateway, as the caller's contract allows."}


def agent_address(public_url: str, agent: OntaixAgent) -> str:
    """The A2A address of the agent under the gateway."""
    return f"{public_url.rstrip('/')}{A2A_BASE_PATH}/{agent.agent_id}"


def card_of(
    agent: OntaixAgent,
    *,
    public_url: str,
    issuer: str,
    with_skills: bool,
    supports_authorization_code: bool = False,
) -> dict[str, Any]:
    """The agent's card, generated from its definition, as JSON for both wire formats.

    Without a token the card gives name, purpose, version, address and authentication, and an
    empty list of skills; the skills are given only to a caller with a gateway token.
    """
    return agent_card_to_dict(
        _card(
            agent,
            public_url,
            issuer,
            with_skills=with_skills,
            supports_authorization_code=supports_authorization_code,
        )
    )


def _card(
    agent: OntaixAgent,
    public_url: str,
    issuer: str,
    *,
    with_skills: bool,
    supports_authorization_code: bool = False,
) -> AgentCard:
    address = agent_address(public_url, agent)
    issuer_path = urlsplit(issuer).path
    endpoint = f"{issuer}/token"
    schemes = {
        _SECURITY_SCHEME: SecurityScheme(
            oauth2_security_scheme=OAuth2SecurityScheme(
                description="A token of the Ontaix authorization server for the gateway.",
                oauth2_metadata_url=f"{public_url.rstrip('/')}/.well-known/"
                f"oauth-authorization-server{issuer_path}",
                flows=OAuthFlows(
                    client_credentials=ClientCredentialsOAuthFlow(
                        token_url=endpoint,
                        scopes=_SCOPES,
                    ),
                ),
            )
        ),
    }
    if supports_authorization_code:
        schemes[f"{_SECURITY_SCHEME}Code"] = SecurityScheme(
            oauth2_security_scheme=OAuth2SecurityScheme(
                description="The same token, under the authorization code grant with PKCE.",
                flows=OAuthFlows(
                    authorization_code=AuthorizationCodeOAuthFlow(
                        authorization_url=f"{issuer}/authorize",
                        token_url=endpoint,
                        scopes=_SCOPES,
                        pkce_required=True,
                    ),
                ),
            )
        )
    return AgentCard(
        name=agent.name,
        description=agent.purpose,
        version=agent.version,
        supported_interfaces=[
            AgentInterface(url=address, protocol_binding="JSONRPC", protocol_version="1.0"),
            AgentInterface(url=address, protocol_binding="JSONRPC", protocol_version="0.3"),
        ],
        capabilities=AgentCapabilities(streaming=False, push_notifications=False),
        security_schemes=schemes,
        security_requirements=[
            SecurityRequirement(schemes={name: StringList(list=[])}) for name in schemes
        ],
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain", "application/json"],
        skills=[
            AgentSkill(id=skill.id, name=skill.name, description=skill.description, tags=["read"])
            for skill in agent.skills
        ]
        if with_skills
        else [],
    )


def build_a2a_app(
    agent: OntaixAgent,
    *,
    clients: ClientRepository,
    runs: RunQueue,
    chains: TaskChainRepository,
    public_url: str,
    issuer: str,
    supports_authorization_code: bool = False,
) -> ASGIApp:
    """The JSON-RPC endpoint of the agent, answering both wire formats on its address."""
    handler = DefaultRequestHandler(
        agent_executor=OntaixAgentExecutor(agent, clients, runs, chains),
        task_store=InMemoryTaskStore(),
        agent_card=_card(
            agent,
            public_url,
            issuer,
            with_skills=True,
            supports_authorization_code=supports_authorization_code,
        ),
    )
    routes = create_jsonrpc_routes(
        handler,
        rpc_url=f"{A2A_BASE_PATH}/{agent.agent_id}",
        context_builder=_TokenContextBuilder(),
        enable_v0_3_compat=True,
    )
    return Starlette(routes=routes)


class OntaixAgentExecutor(AgentExecutor):
    """Turns one accepted task into one queued run, and the run's end into the task's end."""

    def __init__(
        self,
        agent: OntaixAgent,
        clients: ClientRepository,
        runs: RunQueue,
        chains: TaskChainRepository,
    ) -> None:
        self._chains = chains
        self._agent = agent
        self._clients = clients
        self._runs = runs

    async def execute(self, context: RequestContext, event_queue: EventQueue) -> None:
        message = context.message
        if message is None:
            raise ValueError("a task carries a message")
        task = context.current_task or new_task_from_user_message(message)
        if context.current_task is None:
            await event_queue.enqueue_event(task)
        updater = TaskUpdater(event_queue, task.id, task.context_id)
        sender = caller_of(context.call_context.state.get("access_token"), self._clients, task=True)
        refusal = self._refusal(sender)
        if sender is not None and refusal is None:
            try:
                chain, sender = self._chains.accept(
                    sender, self._agent.agent_id, MessageToDict(message.metadata)
                )
            except ChainRefused:
                refusal = ("chain_refused", "The gateway could not verify the task chain.")
        if refusal is not None or sender is None:
            reason, sentence = refusal or ("not_registered", "The sender is not registered.")
            logger.info("task refused: %s agent=%s", reason, self._agent.agent_id)
            await updater.reject(
                updater.new_agent_message([new_text_part(f"{reason}: {sentence}")])
            )
            return
        run = AgentRun(
            run_id=task.id,
            agent=self._agent,
            effective_caller=_effective_caller(sender, self._agent),
            text=context.get_user_input(),
            sender_agent_id=sender.agent_id,
            chain=chain,
        )
        self._runs.submit(run)
        await updater.submit()
        await run.finished.wait()
        if run.status == "cancelled":
            return
        if run.status == "failed":
            sentence = f"{run.reason}: {run.output_text or 'The run failed.'}"
            await updater.failed(updater.new_agent_message([new_text_part(sentence)]))
            return
        parts = [new_text_part(run.output_text or "")]
        if run.output_data is not None:
            parts.append(new_data_part(run.output_data))
        await updater.add_artifact(parts, name="result")
        await updater.complete()

    async def cancel(self, context: RequestContext, event_queue: EventQueue) -> None:
        task_id = context.task_id or ""
        self._runs.cancel(task_id)
        updater = TaskUpdater(event_queue, task_id, context.context_id or "")
        await updater.cancel()

    def _refusal(self, sender: Caller | None) -> tuple[str, str] | None:
        if sender is None:
            return None
        if sender.organization_id != self._agent.organization_id:
            return "not_allowed", "The sender belongs to another organization."
        if self._agent.agent_id not in sender.task_receivers:
            return "receiver_not_named", "The sender's contract does not name this agent."
        return None


class _TokenContextBuilder(DefaultServerCallContextBuilder):
    """Adds the verified gateway token of the request to the call context."""

    def build(self, request: Request) -> Any:
        context = super().build(request)
        context.state["access_token"] = access_token_of(request)
        return context


def _effective_caller(sender: Caller, agent: OntaixAgent) -> Caller:
    """The access of a run started by a task: only what both contracts allow."""
    return Caller(
        client_id=sender.client_id,
        organization_id=agent.organization_id,
        agent_id=agent.agent_id,
        contract_version=f"{sender.contract_version}&{agent.version}",
        allowed_tools=tuple(tool for tool in agent.allowed_tools if tool in sender.allowed_tools),
    )
