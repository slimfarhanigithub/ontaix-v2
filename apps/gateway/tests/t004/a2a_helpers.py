"""A2A client calls of the outside agent of trial T-004, with the A2A Python SDK."""

from __future__ import annotations

import uuid
from typing import Any

import httpx
from a2a.client import A2ACardResolver, ClientConfig, ClientFactory
from a2a.types import (
    CancelTaskRequest,
    GetTaskRequest,
    Message,
    Part,
    Role,
    SendMessageConfiguration,
    SendMessageRequest,
    Task,
)
from google.protobuf.struct_pb2 import Struct

from tests.t004.conftest import TrialGateway
from tests.t004.framework_agent import client_credentials_token, discover


async def gateway_token(trial_gateway: TrialGateway, *, client: str = "framework") -> str:
    """A gateway token for one of the trial's client credentials clients."""
    registered = getattr(trial_gateway, f"{client}_client")
    found = await discover(trial_gateway.mcp_url)
    response = await client_credentials_token(found, registered.client_id, registered.client_secret)
    response.raise_for_status()
    return str(response.json()["access_token"])


async def send_task(
    agent_url: str,
    token: str,
    text: str,
    *,
    return_immediately: bool = False,
    metadata: dict[str, Any] | None = None,
) -> Task:
    """Send a task over A2A 1.0 to the agent's address, after reading its card."""
    message = Message(message_id=str(uuid.uuid4()), role=Role.ROLE_USER, parts=[Part(text=text)])
    if metadata:
        struct = Struct()
        struct.update(metadata)
        message.metadata.CopyFrom(struct)
    request = SendMessageRequest(
        message=message,
        configuration=SendMessageConfiguration(return_immediately=return_immediately),
    )
    async with _http(token) as http:
        card = await A2ACardResolver(http, agent_url).get_agent_card()
        client = ClientFactory(ClientConfig(httpx_client=http, streaming=False)).create(card)
        async for response in client.send_message(request):
            return response.task
    raise AssertionError("no task returned")


async def get_task(agent_url: str, token: str, task_id: str) -> Task:
    async with _http(token) as http:
        card = await A2ACardResolver(http, agent_url).get_agent_card()
        client = ClientFactory(ClientConfig(httpx_client=http, streaming=False)).create(card)
        return await client.get_task(GetTaskRequest(id=task_id))


async def cancel_task(agent_url: str, token: str, task_id: str) -> Task:
    async with _http(token) as http:
        card = await A2ACardResolver(http, agent_url).get_agent_card()
        client = ClientFactory(ClientConfig(httpx_client=http, streaming=False)).create(card)
        return await client.cancel_task(CancelTaskRequest(id=task_id))


def texts_of(task: Task) -> list[str]:
    """Every text of the task's status message and artifacts."""
    texts = [part.text for part in task.status.message.parts if part.text]
    for artifact in task.artifacts:
        texts.extend(part.text for part in artifact.parts if part.text)
    return texts


def _http(token: str) -> httpx.AsyncClient:
    return httpx.AsyncClient(
        headers={"Authorization": f"Bearer {token}", "A2A-Version": "1.0"}, timeout=30.0
    )
