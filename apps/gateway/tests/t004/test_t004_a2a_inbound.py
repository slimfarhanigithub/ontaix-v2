"""Trial T-004, A2A inward: an agent built outside sends tasks to an agent of Ontaix."""

from __future__ import annotations

import asyncio
import uuid

import httpx
import pytest
from a2a.client.card_resolver import parse_agent_card
from a2a.types import TaskState

from tests.t004.a2a_helpers import cancel_task, gateway_token, get_task, send_task, texts_of
from tests.t004.conftest import FRAMEWORK_AGENT_ID, ONTAIX_AGENT_ID, TrialGateway

pytestmark = pytest.mark.anyio

_CARD = "/.well-known/agent-card.json"
_EARLIER_CARD = "/.well-known/agent.json"


async def test_t004_card_without_a_token_has_no_skills(trial_gateway: TrialGateway) -> None:
    async with httpx.AsyncClient() as http:
        response = await http.get(f"{trial_gateway.agent_url}{_CARD}")

    card = response.json()
    assert response.status_code == 200
    assert card["name"] == "Concept finder"
    assert card["description"] == "Finds the concepts of the Live release that a task is about."
    assert card["version"] == "1.0.0"
    assert card["supportedInterfaces"][0]["url"] == trial_gateway.agent_url
    assert card["supportedInterfaces"][0]["protocolVersion"] == "1.0"
    assert set(card["securitySchemes"]) == {"ontaixGateway", "ontaixGatewayCode"}
    assert card["skills"] == []
    # A client of the SDK can read the public card as it is.
    assert parse_agent_card(card).name == "Concept finder"


async def test_t004_card_with_a_token_has_the_skills(trial_gateway: TrialGateway) -> None:
    token = await gateway_token(trial_gateway)

    async with httpx.AsyncClient(headers={"Authorization": f"Bearer {token}"}) as http:
        card = (await http.get(f"{trial_gateway.agent_url}{_CARD}")).json()

    assert [skill["id"] for skill in card["skills"]] == ["find-concepts"]


async def test_t004_card_at_the_earlier_path_carries_the_earlier_fields(
    trial_gateway: TrialGateway,
) -> None:
    async with httpx.AsyncClient() as http:
        current = (await http.get(f"{trial_gateway.agent_url}{_CARD}")).json()
        earlier = await http.get(f"{trial_gateway.agent_url}{_EARLIER_CARD}")

    assert earlier.status_code == 200
    assert earlier.json() == current
    # The fields a client of version 0.3 reads, served in the same document.
    assert current["url"] == trial_gateway.agent_url
    assert current["preferredTransport"] == "JSONRPC"
    assert current["protocolVersion"] == "0.3"


async def test_t004_no_list_of_agents_and_no_card_for_an_unknown_address(
    trial_gateway: TrialGateway,
) -> None:
    async with httpx.AsyncClient() as http:
        listing = await http.get(f"{trial_gateway.url}/a2a/v1/agents")
        unknown = await http.get(f"{trial_gateway.url}/a2a/v1/agents/{uuid.uuid4()}{_CARD}")

    assert listing.status_code == 404
    assert unknown.status_code == 404


async def test_t004_task_without_a_token_is_refused(trial_gateway: TrialGateway) -> None:
    async with httpx.AsyncClient() as http:
        response = await http.post(
            trial_gateway.agent_url,
            json=_v1_send("request for payment"),
            headers={"A2A-Version": "1.0"},
        )

    assert response.status_code == 401
    assert "resource_metadata=" in response.headers["www-authenticate"]


async def test_t004_send_and_get_over_a2a_1_0(trial_gateway: TrialGateway) -> None:
    token = await gateway_token(trial_gateway)

    sent = await send_task(trial_gateway.agent_url, token, "request for payment")
    read = await get_task(trial_gateway.agent_url, token, sent.id)

    assert sent.status.state == TaskState.TASK_STATE_COMPLETED
    assert texts_of(sent) == ["Concepts found: Invoice"]
    assert read.id == sent.id
    assert read.status.state == TaskState.TASK_STATE_COMPLETED
    run = trial_gateway.components.runs.get(sent.id)
    assert run is not None
    assert run.sender_agent_id == FRAMEWORK_AGENT_ID
    assert run.effective_caller.allowed_tools == ("search_concepts", "get_concept")


async def test_t004_cancel_a_task_that_waits_for_the_worker(trial_gateway: TrialGateway) -> None:
    token = await gateway_token(trial_gateway)
    runs = trial_gateway.components.runs
    runs.worker_enabled = False
    try:
        sent = await send_task(
            trial_gateway.agent_url, token, "request for payment", return_immediately=True
        )
        cancelled = await cancel_task(trial_gateway.agent_url, token, sent.id)
    finally:
        runs.worker_enabled = True
    await asyncio.sleep(0.3)
    read = await get_task(trial_gateway.agent_url, token, sent.id)

    assert sent.status.state == TaskState.TASK_STATE_SUBMITTED
    assert cancelled.status.state == TaskState.TASK_STATE_CANCELED
    assert read.status.state == TaskState.TASK_STATE_CANCELED
    run = runs.get(sent.id)
    assert run is not None
    assert run.status == "cancelled"
    assert run.output_text is None


async def test_t004_earlier_wire_format_without_version_header(
    trial_gateway: TrialGateway,
) -> None:
    token = await gateway_token(trial_gateway)
    headers = {"Authorization": f"Bearer {token}"}

    async with httpx.AsyncClient(headers=headers, timeout=30.0) as http:
        sent = (await http.post(trial_gateway.agent_url, json=_v03_send("buys"))).json()
        task_id = sent["result"]["id"]
        read = (
            await http.post(
                trial_gateway.agent_url,
                json={"jsonrpc": "2.0", "id": 2, "method": "tasks/get", "params": {"id": task_id}},
            )
        ).json()

    assert sent["result"]["kind"] == "task"
    assert sent["result"]["status"]["state"] == "completed"
    assert read["result"]["status"]["state"] == "completed"
    texts = [part["text"] for part in read["result"]["artifacts"][0]["parts"] if "text" in part]
    assert texts == ["Concepts found: Customer"]


async def test_t004_earlier_wire_format_with_version_0_3(trial_gateway: TrialGateway) -> None:
    token = await gateway_token(trial_gateway)
    headers = {"Authorization": f"Bearer {token}", "A2A-Version": "0.3"}

    async with httpx.AsyncClient(headers=headers, timeout=30.0) as http:
        sent = (await http.post(trial_gateway.agent_url, json=_v03_send("sells"))).json()

    assert sent["result"]["status"]["state"] == "completed"


async def test_t004_current_method_names_need_the_version_header(
    trial_gateway: TrialGateway,
) -> None:
    token = await gateway_token(trial_gateway)

    async with httpx.AsyncClient(headers={"Authorization": f"Bearer {token}"}) as http:
        response = (await http.post(trial_gateway.agent_url, json=_v1_send("buys"))).json()

    # An empty version header reads as 0.3, and 0.3 has no method SendMessage.
    assert "error" in response
    assert "result" not in response


async def test_t004_streaming_is_refused(trial_gateway: TrialGateway) -> None:
    token = await gateway_token(trial_gateway)
    request = _v1_send("buys")
    request["method"] = "SendStreamingMessage"

    async with httpx.AsyncClient(
        headers={"Authorization": f"Bearer {token}", "A2A-Version": "1.0"}
    ) as http:
        response = (await http.post(trial_gateway.agent_url, json=request)).json()

    assert "error" in response


async def test_t004_sender_whose_contract_does_not_name_the_agent_is_refused(
    trial_gateway: TrialGateway,
) -> None:
    token = await _platform_token(trial_gateway)

    task = await send_task(trial_gateway.agent_url, token, "request for payment")

    assert task.status.state == TaskState.TASK_STATE_REJECTED
    assert texts_of(task)[0].startswith("receiver_not_named:")
    assert trial_gateway.components.runs.get(task.id) is None


async def test_t004_task_whose_chain_holds_the_agent_is_refused(
    trial_gateway: TrialGateway,
) -> None:
    token = await gateway_token(trial_gateway)

    task = await send_task(
        trial_gateway.agent_url,
        token,
        "request for payment",
        metadata={"ontaixChain": [ONTAIX_AGENT_ID]},
    )

    assert task.status.state == TaskState.TASK_STATE_REJECTED
    assert texts_of(task)[0].startswith("chain_refused:")


async def test_t004_run_started_by_a_task_gets_only_what_both_contracts_allow(
    trial_gateway: TrialGateway,
) -> None:
    # The sender's contract allows list_metrics only; the agent's allows search_concepts and
    # get_concept. Their common part is empty, so the run's search is refused.
    token = await gateway_token(trial_gateway, client="narrow")

    task = await send_task(trial_gateway.agent_url, token, "request for payment")

    assert task.status.state == TaskState.TASK_STATE_FAILED
    assert texts_of(task)[0].startswith("not_in_contract:")
    run = trial_gateway.components.runs.get(task.id)
    assert run is not None
    assert run.effective_caller.allowed_tools == ()


async def _platform_token(trial_gateway: TrialGateway) -> str:
    from tests.t004.test_t004_mcp_authorization_code import _authorize, _exchange

    code, verifier = await _authorize(trial_gateway)
    response = await _exchange(trial_gateway, code, verifier=verifier)
    return str(response.json()["access_token"])


def _v1_send(text: str) -> dict[str, object]:
    return {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "SendMessage",
        "params": {
            "message": {
                "messageId": str(uuid.uuid4()),
                "role": "ROLE_USER",
                "parts": [{"text": text}],
            }
        },
    }


def _v03_send(text: str) -> dict[str, object]:
    return {
        "jsonrpc": "2.0",
        "id": 1,
        "method": "message/send",
        "params": {
            "message": {
                "kind": "message",
                "messageId": str(uuid.uuid4()),
                "role": "user",
                "parts": [{"kind": "text", "text": text}],
            }
        },
    }
