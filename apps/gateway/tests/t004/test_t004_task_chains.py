"""Trial T-004: returning tasks need the gateway's own, single-use parent record."""

from __future__ import annotations

import asyncio
import uuid

import httpx
import httpx2
import pytest
from a2a.types import TaskState
from mcp import Client
from mcp.client.streamable_http import streamable_http_client

from app.repositories.task_chain_repository import ChainRefused, append_sender
from app.services.gateway_components import build_components
from app.services.outbound_task_service import OutboundTaskError
from app.services.run_queue import AgentRun
from tests.t004.a2a_helpers import gateway_token, send_task
from tests.t004.conftest import (
    CALLBACK_AGENT_ID,
    FRAMEWORK_AGENT_ID,
    NARROW_AGENT_ID,
    ONTAIX_AGENT,
    ONTAIX_AGENT_ID,
    OUTSIDE_AGENT_NAME,
    RETURN_AGENT,
    TrialGateway,
)

pytestmark = pytest.mark.anyio


def test_t004_depth_counts_the_authenticated_sender() -> None:
    chain = append_sender(("first", "second"), "third", "receiver")
    assert chain == ("first", "second", "third")
    with pytest.raises(ChainRefused):
        append_sender(chain, "fourth", "receiver")
    with pytest.raises(ChainRefused):
        append_sender(("first", "second"), "first", "receiver")


async def _waiting(gateway: TrialGateway) -> dict[str, object]:
    task = await gateway.components.outbound.send_task(
        ONTAIX_AGENT, OUTSIDE_AGENT_NAME, "Remind the customer.", return_immediately=False
    )
    assert task.state == "TASK_STATE_INPUT_REQUIRED"
    return gateway.outside_state.received_metadata[-1]


@pytest.mark.parametrize("version", ["1.0", "0.3"])
async def test_t004_return_needs_a_matching_single_use_parent(
    trial_gateway: TrialGateway, version: str
) -> None:
    metadata = await _waiting(trial_gateway)
    assert metadata["ontaixChain"] == [ONTAIX_AGENT_ID]
    assert isinstance(metadata.get("ontaixParent"), str)
    token = await gateway_token(trial_gateway, client="callback")
    if version == "1.0":
        task = await send_task(trial_gateway.return_url, token, "buys", metadata=metadata)
        assert task.status.state == TaskState.TASK_STATE_COMPLETED
        task_id = task.id
    else:
        request = {
            "jsonrpc": "2.0",
            "id": 1,
            "method": "message/send",
            "params": {
                "message": {
                    "messageId": str(uuid.uuid4()),
                    "kind": "message",
                    "role": "user",
                    "parts": [{"kind": "text", "text": "buys"}],
                    "metadata": metadata,
                }
            },
        }
        async with httpx.AsyncClient(
            headers={"Authorization": f"Bearer {token}", "A2A-Version": "0.3"}
        ) as http:
            accepted = (await http.post(trial_gateway.return_url, json=request)).json()["result"]
        assert accepted["status"]["state"] == "completed"
        task_id = accepted["id"]
    run = trial_gateway.components.runs.get(task_id)
    assert run is not None
    assert run.chain == (ONTAIX_AGENT_ID, CALLBACK_AGENT_ID)
    assert run.effective_caller.allowed_tools == ("search_concepts", "get_concept")
    replay = await send_task(trial_gateway.return_url, token, "buys", metadata=metadata)
    assert replay.status.state == TaskState.TASK_STATE_REJECTED
    assert trial_gateway.components.runs.get(replay.id) is None


async def test_t004_callback_cannot_initiate_or_use_standalone_tools(
    trial_gateway: TrialGateway,
) -> None:
    token = await gateway_token(trial_gateway, client="callback")
    for metadata in [{}, {"ontaixChain": []}, {"ontaixParent": "unknown"}]:
        task = await send_task(trial_gateway.return_url, token, "buys", metadata=metadata)
        assert task.status.state == TaskState.TASK_STATE_REJECTED
        assert trial_gateway.components.runs.get(task.id) is None
    async with (
        httpx2.AsyncClient(headers={"Authorization": f"Bearer {token}"}) as http,
        Client(streamable_http_client(trial_gateway.mcp_url, http_client=http)) as client,
    ):
        assert not (await client.list_tools()).tools
        result = await client.call_tool("search_concepts", {"query": "buys"})
        assert result.is_error


@pytest.mark.parametrize(
    "chain", [None, False, "", {}, [1], ["unknown"], ["a", "a"], ["a", "b", "c"]]
)
async def test_t004_root_cannot_assert_a_chain(trial_gateway: TrialGateway, chain: object) -> None:
    token = await gateway_token(trial_gateway)
    task = await send_task(trial_gateway.agent_url, token, "buys", metadata={"ontaixChain": chain})
    assert task.status.state == TaskState.TASK_STATE_REJECTED
    assert trial_gateway.components.runs.get(task.id) is None


async def test_t004_conflicts_and_wrong_sender_cannot_consume_a_parent(
    trial_gateway: TrialGateway,
) -> None:
    metadata = await _waiting(trial_gateway)
    callback = await gateway_token(trial_gateway, client="callback")
    wrong = await gateway_token(trial_gateway)
    for url, token, presented in [
        (trial_gateway.return_url, wrong, metadata),
        (trial_gateway.agent_url, callback, metadata),
        (trial_gateway.return_url, callback, {**metadata, "ontaixChain": [FRAMEWORK_AGENT_ID]}),
        (trial_gateway.return_url, callback, {**metadata, "ontaixChain": []}),
        (trial_gateway.return_url, callback, {**metadata, "ontaixParent": []}),
        (trial_gateway.return_url, callback, {**metadata, "ontaixParent": "unknown"}),
    ]:
        task = await send_task(url, token, "buys", metadata=presented)
        assert task.status.state == TaskState.TASK_STATE_REJECTED
        assert trial_gateway.components.runs.get(task.id) is None
    results = await asyncio.gather(
        *(
            send_task(trial_gateway.return_url, callback, "buys", metadata=metadata)
            for _ in range(2)
        )
    )
    assert {task.status.state for task in results} == {
        TaskState.TASK_STATE_COMPLETED,
        TaskState.TASK_STATE_REJECTED,
    }


async def test_t004_inherited_access_stays_narrow_across_the_outside_agent(
    trial_gateway: TrialGateway, monkeypatch: pytest.MonkeyPatch
) -> None:
    runs = trial_gateway.components.runs
    body = runs._body
    outbound = trial_gateway.components.outbound

    async def forward(run: AgentRun) -> None:
        if run.agent == ONTAIX_AGENT:
            await outbound.send_task(
                run.agent,
                OUTSIDE_AGENT_NAME,
                "Remind the customer.",
                return_immediately=False,
                source_run=run,
            )
        await body(run)

    monkeypatch.setattr(runs, "_body", forward)
    narrow = await gateway_token(trial_gateway, client="narrow")
    root = await send_task(trial_gateway.agent_url, narrow, "buys")
    first = runs.get(root.id)
    assert first is not None and first.chain == (NARROW_AGENT_ID,)
    metadata = trial_gateway.outside_state.received_metadata[-1]
    assert metadata["ontaixChain"] == [NARROW_AGENT_ID, ONTAIX_AGENT_ID]
    callback = await gateway_token(trial_gateway, client="callback")
    task = await send_task(trial_gateway.return_url, callback, "buys", metadata=metadata)
    assert task.status.state == TaskState.TASK_STATE_FAILED
    run = runs.get(task.id)
    assert run is not None and run.reason == "not_in_contract"
    assert run.chain == (NARROW_AGENT_ID, ONTAIX_AGENT_ID, CALLBACK_AGENT_ID)
    assert run.effective_caller.allowed_tools == ()
    with pytest.raises(OutboundTaskError):
        await outbound.send_task(
            first.agent,
            OUTSIDE_AGENT_NAME,
            "Remind the customer.",
            return_immediately=False,
            source_run=first,
        )


@pytest.mark.parametrize("case", ["missing", "shared", "root", "alias", "foreign", "external"])
async def test_t004_only_dedicated_unambiguous_loopback_clients_can_return(
    trial_gateway: TrialGateway, case: str
) -> None:
    components = trial_gateway.components
    client = components.clients.get(trial_gateway.callback_client.client_id)
    assert client is not None
    outside = components.outbound._receivers[OUTSIDE_AGENT_NAME]
    agents = [ONTAIX_AGENT, RETURN_AGENT]
    others = []
    if case == "missing":
        outside = outside.model_copy(update={"callback_client_id": "unregistered"})
    elif case == "shared":
        others.append(outside.model_copy(update={"name": "Same callback"}))
    elif case == "root":
        client = client.model_copy(update={"callback_only": False})
    elif case == "alias":
        client = client.model_copy(update={"agent_id": ONTAIX_AGENT_ID})
    elif case == "foreign":
        client = client.model_copy(update={"organization_id": "different"})
    elif case == "external":
        outside = outside.model_copy(update={"card_url": "https://outside.invalid/card"})
    with pytest.raises(ValueError):
        build_components(
            components.settings, clients=[client], agents=agents, outside_agents=[outside, *others]
        )


async def test_t004_pending_returns_expire_and_capacity_fails_closed(
    trial_gateway: TrialGateway, monkeypatch: pytest.MonkeyPatch
) -> None:
    metadata = await _waiting(trial_gateway)
    assert metadata.get("ontaixParent")
    from app.repositories import task_chain_repository as chains

    callback = await gateway_token(trial_gateway, client="callback")
    monkeypatch.setattr(chains, "TRIAL_PENDING_LIMIT", 1)
    before = len(trial_gateway.outside_state.received_metadata)
    with pytest.raises(OutboundTaskError):
        await _waiting(trial_gateway)
    assert len(trial_gateway.outside_state.received_metadata) == before
    later = chains.monotonic() + chains.TRIAL_RETURN_SECONDS
    monkeypatch.setattr(chains, "monotonic", lambda: later)
    task = await send_task(trial_gateway.return_url, callback, "buys", metadata=metadata)
    assert task.status.state == TaskState.TASK_STATE_REJECTED
    assert (await _waiting(trial_gateway))["ontaixParent"] != metadata["ontaixParent"]


async def test_t004_linked_receiver_interface_must_stay_on_loopback(
    trial_gateway: TrialGateway, monkeypatch: pytest.MonkeyPatch
) -> None:
    from app.utilities.card_digest import card_digest

    outbound = trial_gateway.components.outbound
    receiver = outbound._receivers[OUTSIDE_AGENT_NAME]
    async with httpx.AsyncClient() as http:
        card = (await http.get(receiver.card_url)).json()
    card["supportedInterfaces"][0]["url"] = "https://outside.invalid/a2a"
    approved = receiver.model_copy(update={"card_sha256": card_digest(card)})
    monkeypatch.setitem(outbound._receivers, OUTSIDE_AGENT_NAME, approved)

    async def local_card(_http, _url):
        return httpx.Response(200, json=card, request=httpx.Request("GET", receiver.card_url))

    monkeypatch.setattr(httpx.AsyncClient, "get", local_card)

    # Fail locally if the client ever tries to send to this configured address.
    async def no_dispatch(*args, **kwargs):
        pytest.fail("The non-loopback interface must be refused before dispatch")

    monkeypatch.setattr(httpx.AsyncClient, "send", no_dispatch)
    with pytest.raises(OutboundTaskError):
        await _waiting(trial_gateway)
