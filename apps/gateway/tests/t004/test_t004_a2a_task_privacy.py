"""Trial T-004, A2A: a task is visible only to the client that sent it.

The A2A SDK keys its task store by the caller's user name, which the gateway's bearer check sets
to the token's `client_id`. This test holds that property, so that an upgrade of the SDK cannot
let one client read, cancel or list the task of another.
"""

from __future__ import annotations

import uuid
from typing import Any

import httpx
import pytest

from tests.t004.a2a_helpers import gateway_token, send_task
from tests.t004.conftest import TrialGateway

pytestmark = pytest.mark.anyio

_TASK_NOT_FOUND = -32001


async def test_t004_another_client_cannot_read_cancel_or_list_a_task(
    trial_gateway: TrialGateway,
) -> None:
    owner_token = await gateway_token(trial_gateway, client="framework")
    other_token = await gateway_token(trial_gateway, client="narrow")
    runs = trial_gateway.components.runs
    runs.worker_enabled = False
    try:
        # A task that is not terminal, so that a cancel by the other client would take effect.
        task = await send_task(
            trial_gateway.agent_url, owner_token, "request for payment", return_immediately=True
        )
        url = trial_gateway.agent_url

        get_current = await _rpc(url, other_token, "1.0", "GetTask", {"id": task.id})
        cancel_current = await _rpc(url, other_token, "1.0", "CancelTask", {"id": task.id})
        listed_current = await _rpc(url, other_token, "1.0", "ListTasks", {})
        get_earlier = await _rpc(url, other_token, "0.3", "tasks/get", {"id": task.id})
        cancel_earlier = await _rpc(url, other_token, "0.3", "tasks/cancel", {"id": task.id})
        owner_view = await _rpc(url, owner_token, "1.0", "GetTask", {"id": task.id})
        owner_list = await _rpc(url, owner_token, "1.0", "ListTasks", {})

        for refused in (get_current, cancel_current, get_earlier, cancel_earlier):
            assert "result" not in refused
            assert refused["error"]["code"] == _TASK_NOT_FOUND
        # The other client's list holds only its own tasks, none of the owner's.
        listed_ids = [listed["id"] for listed in listed_current["result"].get("tasks", [])]
        assert task.id not in listed_ids
        other_client_id = trial_gateway.narrow_client.client_id
        for listed_id in listed_ids:
            listed_run = runs.get(listed_id)
            assert listed_run is not None
            assert listed_run.effective_caller.client_id == other_client_id
        # The owner still sees its task, untouched by the other client's cancel.
        assert owner_view["result"]["status"]["state"] == "TASK_STATE_SUBMITTED"
        assert task.id in [listed["id"] for listed in owner_list["result"]["tasks"]]
        assert runs.get(task.id) is not None and runs.get(task.id).status == "queued"  # type: ignore[union-attr]
    finally:
        runs.cancel(task.id)
        runs.worker_enabled = True


async def _rpc(
    url: str, token: str, version: str, method: str, params: dict[str, Any]
) -> dict[str, Any]:
    async with httpx.AsyncClient(
        headers={"Authorization": f"Bearer {token}", "A2A-Version": version}, timeout=30.0
    ) as http:
        response = await http.post(
            url,
            json={"jsonrpc": "2.0", "id": str(uuid.uuid4()), "method": method, "params": params},
        )
    response.raise_for_status()
    return response.json()
