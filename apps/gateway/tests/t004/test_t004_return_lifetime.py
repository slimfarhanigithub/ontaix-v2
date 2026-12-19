"""Trial T-004: only an outstanding outbound task can authorize a return."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import pytest
from a2a.client import Client
from a2a.types import CancelTaskRequest, SendMessageRequest, TaskState

from tests.t004.a2a_helpers import gateway_token, send_task, texts_of
from tests.t004.conftest import ONTAIX_AGENT, OUTSIDE_AGENT_NAME, TrialGateway

pytestmark = pytest.mark.anyio


async def _assert_return_refused(gateway: TrialGateway) -> None:
    metadata = gateway.outside_state.received_metadata[-1]
    token = await gateway_token(gateway, client="callback")
    task = await send_task(gateway.return_url, token, "buys", metadata=metadata)

    assert task.status.state == TaskState.TASK_STATE_REJECTED
    assert texts_of(task)[0].startswith("chain_refused:")
    assert gateway.components.runs.get(task.id) is None
    assert metadata.get("ontaixParent")


async def test_t004_completed_task_closes_its_return(trial_gateway: TrialGateway) -> None:
    sent = await trial_gateway.components.outbound.send_task(
        ONTAIX_AGENT, OUTSIDE_AGENT_NAME, "record INV-123", return_immediately=False
    )
    assert sent.state == "TASK_STATE_COMPLETED"

    await _assert_return_refused(trial_gateway)


async def test_t004_terminal_reply_closes_before_connection_teardown(
    trial_gateway: TrialGateway, monkeypatch: pytest.MonkeyPatch
) -> None:
    outbound = trial_gateway.components.outbound
    connect = outbound._client

    @asynccontextmanager
    async def delayed_close(name: str) -> AsyncIterator[Client]:
        async with connect(name) as client:
            yield client
            await _assert_return_refused(trial_gateway)

    monkeypatch.setattr(outbound, "_client", delayed_close)
    task = await outbound.send_task(
        ONTAIX_AGENT, OUTSIDE_AGENT_NAME, "record INV-123", return_immediately=False
    )
    assert task.state == "TASK_STATE_COMPLETED"


@pytest.mark.parametrize("cancel_locally", [True, False])
async def test_t004_cancellation_closes_a_waiting_return(
    trial_gateway: TrialGateway, cancel_locally: bool
) -> None:
    outbound = trial_gateway.components.outbound
    sent = await outbound.send_task(
        ONTAIX_AGENT, OUTSIDE_AGENT_NAME, "Remind the customer.", return_immediately=False
    )
    assert sent.state == "TASK_STATE_INPUT_REQUIRED"
    if cancel_locally:
        terminal = await outbound.cancel_task(OUTSIDE_AGENT_NAME, sent.task_id)
    else:
        # Cancel at the receiver first. The gateway learns of it only through GetTask.
        async with outbound._client(OUTSIDE_AGENT_NAME) as client:
            await client.cancel_task(CancelTaskRequest(id=sent.task_id))
        terminal = await outbound.get_task(OUTSIDE_AGENT_NAME, sent.task_id)
    assert terminal.state == "TASK_STATE_CANCELED"

    await _assert_return_refused(trial_gateway)


async def test_t004_terminal_get_closes_before_connection_teardown(
    trial_gateway: TrialGateway, monkeypatch: pytest.MonkeyPatch
) -> None:
    outbound = trial_gateway.components.outbound
    sent = await outbound.send_task(
        ONTAIX_AGENT, OUTSIDE_AGENT_NAME, "Remind the customer.", return_immediately=False
    )
    connect = outbound._client
    async with connect(OUTSIDE_AGENT_NAME) as client:
        await client.cancel_task(CancelTaskRequest(id=sent.task_id))

    @asynccontextmanager
    async def delayed_close(name: str) -> AsyncIterator[Client]:
        async with connect(name) as client:
            yield client
            await _assert_return_refused(trial_gateway)

    monkeypatch.setattr(outbound, "_client", delayed_close)
    task = await outbound.get_task(OUTSIDE_AGENT_NAME, sent.task_id)
    assert task.state == "TASK_STATE_CANCELED"


@pytest.mark.parametrize("lost", [True, False])
async def test_t004_only_an_acknowledged_pending_task_opens_a_return(
    trial_gateway: TrialGateway, monkeypatch: pytest.MonkeyPatch, lost: bool
) -> None:
    outbound = trial_gateway.components.outbound
    connect = outbound._client

    @asynccontextmanager
    async def pause_reply(name: str) -> AsyncIterator[Client]:
        async with connect(name) as client:
            send = client.send_message

            async def interrupted(request: SendMessageRequest):
                async for response in send(request):
                    if response.HasField("task"):
                        assert response.task.status.state == TaskState.TASK_STATE_INPUT_REQUIRED
                        # The peer has the metadata, but the gateway has no reply yet.
                        await _assert_return_refused(trial_gateway)
                        if lost:
                            raise ConnectionError("Lost reply after dispatch")
                    yield response

            monkeypatch.setattr(client, "send_message", interrupted)
            yield client

    monkeypatch.setattr(outbound, "_client", pause_reply)
    sending = outbound.send_task(
        ONTAIX_AGENT, OUTSIDE_AGENT_NAME, "Remind the customer.", return_immediately=False
    )
    if lost:
        with pytest.raises(ConnectionError, match="Lost reply after dispatch"):
            await sending
        await _assert_return_refused(trial_gateway)
    else:
        sent = await sending
        assert sent.state == "TASK_STATE_INPUT_REQUIRED"
        metadata = trial_gateway.outside_state.received_metadata[-1]
        token = await gateway_token(trial_gateway, client="callback")
        task = await send_task(trial_gateway.return_url, token, "buys", metadata=metadata)
        assert task.status.state == TaskState.TASK_STATE_COMPLETED
