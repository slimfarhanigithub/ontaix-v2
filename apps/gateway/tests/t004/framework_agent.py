"""The first outside agent of trial T-004, built in Pydantic AI (MIT).

It plays an agent built elsewhere: it knows only the MCP address of the gateway, its client
identifier and its secret. It finds the authorization server from the gateway's Protected
Resource Metadata, takes a token under client credentials for the gateway as resource (RFC
8707), and runs a Pydantic AI agent whose toolset is the gateway's MCP door.

The agent runs without a language model: its model is a scripted `FunctionModel` that calls
`search_concepts` once with the task text and then answers with the labels it read. The trial
tests the connection, the sign-in and the tools, which need no model.
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Any
from urllib.parse import urlsplit

import httpx2
from pydantic_ai import Agent
from pydantic_ai.mcp import MCPToolset
from pydantic_ai.messages import (
    ModelMessage,
    ModelRequest,
    ModelResponse,
    TextPart,
    ToolCallPart,
    ToolReturnPart,
    UserPromptPart,
)
from pydantic_ai.models.function import AgentInfo, FunctionModel

_RESOURCE_METADATA = re.compile(r'resource_metadata="([^"]+)"')


@dataclass(frozen=True)
class Discovery:
    """What the agent learned about the gateway before it had a token."""

    challenge_status: int
    resource: str
    issuer: str
    token_endpoint: str
    registration_endpoint: str | None


async def discover(mcp_url: str) -> Discovery:
    """Follow the 401 challenge to the Protected Resource Metadata and the issuer's metadata."""
    async with httpx2.AsyncClient() as http:
        challenge = await http.post(
            mcp_url,
            json={"jsonrpc": "2.0", "id": 1, "method": "server/discover", "params": {}},
            headers={"Accept": "application/json, text/event-stream"},
        )
        match = _RESOURCE_METADATA.search(challenge.headers.get("www-authenticate", ""))
        if match is None:
            raise RuntimeError("the gateway did not point to its resource metadata")
        resource_metadata = (await http.get(match.group(1))).raise_for_status().json()
        issuer = urlsplit(resource_metadata["authorization_servers"][0])
        # RFC 8414: the well-known segment goes between the host and the issuer's path.
        metadata_url = (
            f"{issuer.scheme}://{issuer.netloc}/.well-known/oauth-authorization-server{issuer.path}"
        )
        issuer_metadata = (await http.get(metadata_url)).raise_for_status().json()
    return Discovery(
        challenge_status=challenge.status_code,
        resource=resource_metadata["resource"],
        issuer=issuer_metadata["issuer"],
        token_endpoint=issuer_metadata["token_endpoint"],
        registration_endpoint=issuer_metadata.get("registration_endpoint"),
    )


async def client_credentials_token(
    discovery: Discovery, client_id: str, client_secret: str, *, resource: str | None = None
) -> httpx2.Response:
    """Ask the token endpoint for a token under client credentials, for the gateway."""
    async with httpx2.AsyncClient() as http:
        return await http.post(
            discovery.token_endpoint,
            data={"grant_type": "client_credentials", "resource": resource or discovery.resource},
            auth=(client_id, client_secret),
        )


def scripted_model() -> FunctionModel:
    """A model with no language model behind it: one tool call, then an answer from its result."""

    def respond(messages: list[ModelMessage], info: AgentInfo) -> ModelResponse:
        returned = [
            part
            for message in messages
            if isinstance(message, ModelRequest)
            for part in message.parts
            if isinstance(part, ToolReturnPart)
        ]
        if not returned:
            prompt = next(
                part.content
                for message in messages
                if isinstance(message, ModelRequest)
                for part in message.parts
                if isinstance(part, UserPromptPart)
            )
            return ModelResponse(
                parts=[ToolCallPart("search_concepts", {"query": str(prompt), "limit": 5})]
            )
        labels = _labels(returned[-1].content)
        return ModelResponse(parts=[TextPart("Concepts found: " + ", ".join(labels))])

    return FunctionModel(respond, model_name="t004-scripted")


def framework_agent(mcp_url: str, access_token: str) -> tuple[Agent[None, str], MCPToolset[None]]:
    """The outside agent and its MCP toolset, signed in with the given gateway token."""
    toolset: MCPToolset[None] = MCPToolset(mcp_url, auth=access_token, id="ontaix-gateway")
    agent: Agent[None, str] = Agent(scripted_model(), toolsets=[toolset], name="t004-framework")
    return agent, toolset


def _labels(content: Any) -> list[str]:
    data = content if isinstance(content, dict) else json.loads(str(content))
    return [concept["label"] for concept in data.get("concepts", [])]
