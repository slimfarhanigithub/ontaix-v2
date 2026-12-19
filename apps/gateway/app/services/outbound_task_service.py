"""Tasks from an agent of Ontaix to an agent built elsewhere, through the gateway only.

Before a task leaves, the gateway reads the receiver's card again and compares its address,
skills and authentication with the card its Owner approved; a difference holds the task. It
signs in the way the card asks, with a credential from the secret store, and sends the task over
A2A 1.0. What comes back is untrusted content.
"""

from __future__ import annotations

import logging
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from a2a.client import Client, ClientConfig, ClientFactory
from a2a.client.card_resolver import parse_agent_card
from a2a.types import (
    AgentCard,
    CancelTaskRequest,
    GetTaskRequest,
    Message,
    Part,
    Role,
    SendMessageConfiguration,
    SendMessageRequest,
    Task,
    TaskState,
)
from a2a.utils.constants import PROTOCOL_VERSION_CURRENT, VERSION_HEADER
from google.protobuf.struct_pb2 import Struct

from app.clients.secret_store import SecretStore
from app.models.agents.ontaix_agent import OntaixAgent
from app.models.agents.outside_agent import OutsideAgent
from app.models.agents.task_view import TaskView
from app.repositories.task_chain_repository import (
    CHAIN_METADATA_KEY,
    PARENT_METADATA_KEY,
    ChainRefused,
    TaskChainRepository,
    append_sender,
    loopback,
)
from app.services.run_queue import AgentRun, RunQueue
from app.utilities.card_digest import card_digest

logger = logging.getLogger(__name__)

_TIMEOUT_SECONDS = 30.0


class OutboundTaskError(Exception):
    """A task that does not leave, with its machine-readable reason."""

    def __init__(self, reason: str, sentence: str) -> None:
        super().__init__(sentence)
        self.reason = reason
        self.sentence = sentence


class OutboundTaskService:
    """Sends, reads and cancels tasks at agents built elsewhere whose card was approved."""

    def __init__(
        self,
        receivers: list[OutsideAgent],
        secrets: SecretStore,
        *,
        chains: TaskChainRepository | None = None,
        runs: RunQueue | None = None,
        agents: dict[str, OntaixAgent] | None = None,
    ) -> None:
        self._receivers = {receiver.name: receiver for receiver in receivers}
        self._secrets = secrets
        self._runs = runs
        self._agents = agents or {}
        self._chains = chains or TaskChainRepository([], [], receivers, "")

    async def send_task(
        self,
        sender: OntaixAgent,
        receiver_name: str,
        text: str,
        *,
        return_immediately: bool,
        source_run: AgentRun | None = None,
    ) -> TaskView:
        """Only a live run held by the gateway can supply earlier hops and inherited access."""
        if receiver_name not in sender.task_receivers:
            raise OutboundTaskError(
                "receiver_not_named", "The sender's contract does not name this agent."
            )
        receiver = self._receivers.get(receiver_name)
        if receiver is None:
            raise OutboundTaskError("receiver_not_named", "No approved card for this agent.")
        parent = None
        try:
            if (
                receiver.callback_client_id is not None
                and self._agents.get(sender.agent_id) != sender
            ):
                raise ChainRefused
            async with self._client(receiver_name) as client:
                chain, tools, version = (), sender.allowed_tools, sender.version
                if source_run is not None:
                    if (
                        self._runs is None
                        or self._runs.get(source_run.run_id) is not source_run
                        or source_run.status != "running"
                        or source_run.agent != sender
                    ):
                        raise ChainRefused
                    chain = source_run.chain
                    inherited = source_run.effective_caller
                    tools = tuple(tool for tool in tools if tool in inherited.allowed_tools)
                    version = inherited.contract_version
                chain = append_sender(chain, sender.agent_id, None)
                metadata = Struct()
                metadata.update({CHAIN_METADATA_KEY: list(chain)})
                if receiver.callback_client_id is not None:
                    parent = self._chains.reserve(receiver, sender, chain, tools, version)
                    metadata.update({PARENT_METADATA_KEY: parent})
                view = await _dispatch(client, receiver_name, text, metadata, return_immediately)
            if parent and _pending(view):
                self._chains.attach(parent, view.task_id)
                parent = None
            return view
        except ChainRefused as error:
            raise OutboundTaskError("chain_refused", "The task chain is not allowed.") from error
        finally:
            if parent:
                self._chains.discard(parent)

    async def get_task(self, receiver_name: str, task_id: str) -> TaskView:
        """Read a task at the receiver again, closing its return if it is no longer pending."""
        read = False
        try:
            async with self._client(receiver_name) as client:
                view = _view(receiver_name, await client.get_task(GetTaskRequest(id=task_id)))
                if view.task_id != task_id or not _pending(view):
                    self._chains.close_task(receiver_name, task_id)
            read = True
            return view
        finally:
            if not read:
                self._chains.close_task(receiver_name, task_id)

    async def cancel_task(self, receiver_name: str, task_id: str) -> TaskView:
        """Close the return before requesting cancellation at the receiver."""
        self._chains.close_task(receiver_name, task_id)
        async with self._client(receiver_name) as client:
            return _view(receiver_name, await client.cancel_task(CancelTaskRequest(id=task_id)))

    @asynccontextmanager
    async def _client(self, receiver_name: str) -> AsyncIterator[Client]:
        receiver = self._receivers.get(receiver_name)
        if receiver is None:
            raise OutboundTaskError("receiver_not_named", "No approved card for this agent.")
        linked = receiver.callback_client_id is not None
        if linked and not loopback(receiver.card_url):
            raise OutboundTaskError("not_allowed", "Task returns require a local receiver.")
        async with httpx.AsyncClient(timeout=_TIMEOUT_SECONDS, trust_env=not linked) as http:
            response = await http.get(receiver.card_url)
            response.raise_for_status()
            raw_card = response.json()
            if card_digest(raw_card) != receiver.card_sha256:
                logger.warning("task held: the card of %s changed", receiver_name)
                raise OutboundTaskError(
                    "card_changed",
                    "The card differs from the approved one; tasks wait for its Owner.",
                )
            card = parse_agent_card(raw_card)
            if linked and any(not loopback(i.url) for i in card.supported_interfaces):
                raise OutboundTaskError("not_allowed", "Task returns require a local receiver.")
            http.headers.update(self._sign_in_headers(receiver, card))
            http.headers[VERSION_HEADER] = PROTOCOL_VERSION_CURRENT
            client = ClientFactory(ClientConfig(httpx_client=http, streaming=False)).create(card)
            yield client

    def _sign_in_headers(self, receiver: OutsideAgent, card: AgentCard) -> dict[str, str]:
        for scheme in card.security_schemes.values():
            if scheme.HasField("api_key_security_scheme"):
                api_key = scheme.api_key_security_scheme
                if api_key.location.lower() != "header":
                    continue
                secret = self._secrets.get(receiver.secret_name) if receiver.secret_name else None
                if secret is None:
                    raise OutboundTaskError("not_allowed", "Credentials: Not set.")
                return {api_key.name: secret}
        if not card.security_schemes:
            return {}
        raise OutboundTaskError(
            "not_allowed", "The early gateway signs in with an API key in a header only."
        )


def _pending(view: TaskView) -> bool:
    return bool(view.task_id) and view.state in {
        "TASK_STATE_SUBMITTED",
        "TASK_STATE_WORKING",
        "TASK_STATE_INPUT_REQUIRED",
        "TASK_STATE_AUTH_REQUIRED",
    }


async def _dispatch(
    client: Client, receiver_name: str, text: str, metadata: Struct, return_immediately: bool
) -> TaskView:
    request = SendMessageRequest(
        message=Message(
            message_id=str(uuid.uuid4()),
            role=Role.ROLE_USER,
            parts=[Part(text=text)],
            metadata=metadata,
        ),
        configuration=SendMessageConfiguration(return_immediately=return_immediately),
    )
    async for response in client.send_message(request):
        if response.HasField("task"):
            return _view(receiver_name, response.task)
        if response.HasField("message"):
            texts = tuple(part.text for part in response.message.parts if part.text)
            return TaskView(receiver=receiver_name, task_id="", state="MESSAGE", texts=texts)
    raise OutboundTaskError("unavailable", "The receiver returned no task.")


def _view(receiver_name: str, task: Task) -> TaskView:
    texts = [part.text for part in task.status.message.parts if part.text]
    for artifact in task.artifacts:
        texts.extend(part.text for part in artifact.parts if part.text)
    return TaskView(
        receiver=receiver_name,
        task_id=task.id,
        state=TaskState.Name(task.status.state),
        texts=tuple(texts),
    )
