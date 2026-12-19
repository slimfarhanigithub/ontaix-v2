"""Trial T-004, A2A outward: the gateway sends a task of an agent of Ontaix to an outside agent."""

from __future__ import annotations

import pytest

from app.clients.secret_store import ProcessSecretStore
from app.models.agents.outside_agent import OutsideAgent
from app.services.outbound_task_service import OutboundTaskError, OutboundTaskService
from tests.t004.conftest import (
    ONTAIX_AGENT,
    ONTAIX_AGENT_ID,
    OUTSIDE_AGENT_NAME,
    OUTSIDE_SECRET_NAME,
    TrialGateway,
)

pytestmark = pytest.mark.anyio


async def test_t004_gateway_sends_a_task_and_reads_it_again(trial_gateway: TrialGateway) -> None:
    outbound = trial_gateway.components.outbound

    sent = await outbound.send_task(
        ONTAIX_AGENT,
        OUTSIDE_AGENT_NAME,
        "Remind the customer of record INV-1001.",
        return_immediately=False,
    )
    read = await outbound.get_task(OUTSIDE_AGENT_NAME, sent.task_id)

    assert sent.state == "TASK_STATE_COMPLETED"
    assert sent.texts == ("Reminder drafted for record INV-1001.",)
    assert read.state == "TASK_STATE_COMPLETED"
    # The chain of agents travels with the task.
    assert trial_gateway.outside_state.received_metadata[-1]["ontaixChain"] == [ONTAIX_AGENT_ID]


async def test_t004_gateway_cancels_a_task_that_waits_for_input(
    trial_gateway: TrialGateway,
) -> None:
    outbound = trial_gateway.components.outbound

    sent = await outbound.send_task(
        ONTAIX_AGENT, OUTSIDE_AGENT_NAME, "Remind the customer.", return_immediately=False
    )
    cancelled = await outbound.cancel_task(OUTSIDE_AGENT_NAME, sent.task_id)
    read = await outbound.get_task(OUTSIDE_AGENT_NAME, sent.task_id)

    assert sent.state == "TASK_STATE_INPUT_REQUIRED"
    assert sent.texts == ("Which record?",)
    assert cancelled.state == "TASK_STATE_CANCELED"
    assert read.state == "TASK_STATE_CANCELED"


async def test_t004_task_to_a_receiver_the_contract_does_not_name_does_not_leave(
    trial_gateway: TrialGateway,
) -> None:
    sender = ONTAIX_AGENT.model_copy(update={"task_receivers": ()})
    received_before = len(trial_gateway.outside_state.received_texts)

    with pytest.raises(OutboundTaskError) as refused:
        await trial_gateway.components.outbound.send_task(
            sender, OUTSIDE_AGENT_NAME, "record INV-1", return_immediately=False
        )

    assert refused.value.reason == "receiver_not_named"
    assert len(trial_gateway.outside_state.received_texts) == received_before


async def test_t004_named_receiver_without_an_approved_card_reports_the_missing_card() -> None:
    outbound = OutboundTaskService([], ProcessSecretStore())

    with pytest.raises(OutboundTaskError) as refused:
        await outbound.send_task(
            ONTAIX_AGENT, OUTSIDE_AGENT_NAME, "record INV-1", return_immediately=False
        )

    assert refused.value.reason == "receiver_not_named"
    assert refused.value.sentence == "No approved card for this agent."


async def test_t004_changed_card_holds_the_task(trial_gateway: TrialGateway) -> None:
    state = trial_gateway.outside_state
    received_before = len(state.received_texts)
    approved_skills = list(state.skills)
    state.skills.append("Send the reminder by email")
    try:
        with pytest.raises(OutboundTaskError) as held:
            await trial_gateway.components.outbound.send_task(
                ONTAIX_AGENT, OUTSIDE_AGENT_NAME, "record INV-2", return_immediately=False
            )
    finally:
        state.skills[:] = approved_skills

    assert held.value.reason == "card_changed"
    assert len(state.received_texts) == received_before


async def test_t004_no_task_leaves_before_credentials_are_set(
    trial_gateway: TrialGateway,
) -> None:
    approved = OutsideAgent(
        name=OUTSIDE_AGENT_NAME,
        card_url=f"{trial_gateway.outside_url}/.well-known/agent-card.json",
        card_sha256=_approved_digest(trial_gateway),
        secret_name=OUTSIDE_SECRET_NAME,
    )
    without_secret = OutboundTaskService([approved], ProcessSecretStore())

    with pytest.raises(OutboundTaskError) as refused:
        await without_secret.send_task(
            ONTAIX_AGENT, OUTSIDE_AGENT_NAME, "record INV-3", return_immediately=False
        )

    assert refused.value.sentence == "Credentials: Not set."


def _approved_digest(trial_gateway: TrialGateway) -> str:
    receivers = trial_gateway.components.outbound._receivers  # noqa: SLF001
    return receivers[OUTSIDE_AGENT_NAME].card_sha256
