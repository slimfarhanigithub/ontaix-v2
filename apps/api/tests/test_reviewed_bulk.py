"""An optional review of the caller's entire visible queue guards both bulk decisions."""

from __future__ import annotations

import uuid

import httpx
import pytest

from tests.conftest import Persona, TenantFixture
from tests.test_cross_company_scope import _equivalence
from tests.test_proposals import propose_concept
from tests.test_teach_extraction import configure

pytestmark = pytest.mark.asyncio(loop_scope="session")
BULK = pytest.mark.parametrize("operation", ["approve-all", "reject-all"])


async def _review(client: httpx.AsyncClient, actor: Persona) -> list[dict]:
    page = await client.get("/proposals", headers=actor.headers)
    assert page.status_code == 200, page.text
    data = page.json()
    assert len(data["items"]) == data["total"]
    return [
        {
            "id": proposal["id"],
            "revision": proposal["revision"],
            "state": proposal["state"],
            "canDecide": proposal["decision"]["canDecide"],
            "ready": proposal["ready"],
        }
        for proposal in data["items"]
    ]


async def _propose(client: httpx.AsyncClient, tenant: TenantFixture, name: str) -> None:
    result = await propose_concept(client, tenant, tenant.builder, name, tenant.root_id)
    assert result.status_code == 202, result.text


# proves: US-022/C1 FR-MOD-05
@BULK
@pytest.mark.parametrize("change", ["add", "edit", "replace"])
async def test_bulk_requires_fresh_review_after_another_person_changes_the_queue(
    client: httpx.AsyncClient, tenant: TenantFixture, operation: str, change: str
) -> None:
    actor = tenant.governor
    await _propose(client, tenant, "Assembly")
    await _propose(client, tenant, "Workshop")
    reviewed = await _review(client, actor)
    assert len(reviewed) == 2
    path = f"/proposals/{reviewed[0]['id']}"
    if change == "edit":
        edit = await client.patch(
            path, headers=tenant.builder.headers, json={"revision": 0, "label": "Factory"}
        )
        assert edit.status_code == 200, edit.text
    else:
        if change == "replace":
            decided = await client.post(f"{path}/reject", headers=tenant.owner.headers)
            assert decided.status_code == 200, decided.text
        await _propose(client, tenant, "Tool")

    current = await _review(client, actor)
    response = await client.post(
        f"/proposals/{operation}", headers=actor.headers, json={"reviewed": reviewed}
    )
    assert response.status_code == 409, response.text
    assert response.json()["code"] == "proposal_queue_changed"
    assert all(row["id"] not in response.text for row in current + reviewed)
    assert await _review(client, actor) == current

    retry = await client.post(
        f"/proposals/{operation}", headers=actor.headers, json={"reviewed": current[::-1]}
    )
    assert retry.status_code == 200, retry.text
    result = "approved" if operation == "approve-all" else "rejected"
    assert retry.json()[result] == len(current)
    assert await _review(client, actor) == []


@BULK
async def test_bulk_checks_every_reviewed_field_and_never_treats_an_empty_review_as_legacy(
    client: httpx.AsyncClient, tenant: TenantFixture, operation: str
) -> None:
    actor = tenant.governor
    await _propose(client, tenant, "Warehouse")
    reviewed = await _review(client, actor)
    (row,) = reviewed
    mismatches = [
        {"id": str(uuid.uuid4())},
        {"revision": row["revision"] + 1},
        {"state": "half_approved"},
        {"canDecide": not row["canDecide"]},
        {"ready": not row["ready"]},
    ]
    for stale in [[], *[[{**row, **different}] for different in mismatches]]:
        refused = await client.post(
            f"/proposals/{operation}", headers=actor.headers, json={"reviewed": stale}
        )
        assert refused.status_code == 409, refused.text
        assert refused.json()["code"] == "proposal_queue_changed"
    assert await _review(client, actor) == reviewed


@BULK
async def test_invalid_reviews_never_fall_back_to_an_unconditional_bulk_decision(
    client: httpx.AsyncClient, tenant: TenantFixture, operation: str
) -> None:
    actor = tenant.governor
    await _propose(client, tenant, "Warehouse")
    reviewed = await _review(client, actor)
    (row,) = reviewed
    path = f"/proposals/{operation}"
    snake = {**row, "can_decide": row["canDecide"]}
    del snake["canDecide"]
    for body in [
        {"reviewed": [snake]},
        {},
        {"reviewed": None},
        {"reviewed": [row, {**row, "revision": 4}]},
        {"reviewed": [{**row, "canDecide": "false"}]},
        {"reviewed": [{**row, "revision": True}]},
        {"reviewed": [{**row, "ready": 1}]},
        {"reviewed": [{**row, "state": "approved"}]},
        {"reviewed": [{**row, "text": "Other"}]},
        {"reviewed": [{"id": row["id"]}]},
    ]:
        invalid = await client.post(path, headers=actor.headers, json=body)
        assert invalid.status_code == 422, invalid.text
        assert invalid.json()["code"] == "validation_failed"
    null_body = await client.post(
        path, headers={**actor.headers, "Content-Type": "application/json"}, content=b"null"
    )
    assert null_body.status_code == 422, null_body.text
    assert await _review(client, actor) == reviewed


@BULK
async def test_bulk_allows_only_the_reviewed_scope_and_leaves_hidden_proposals_alone(
    client: httpx.AsyncClient, tenant: TenantFixture, operation: str
) -> None:
    foreign = (await _equivalence(client, tenant))["proposal"]
    await _propose(client, tenant, "Plant")
    reviewed = await _review(client, tenant.owner)
    assert len(reviewed) == 1
    assert foreign["id"] != reviewed[0]["id"]
    response = await client.post(
        f"/proposals/{operation}", headers=tenant.owner.headers, json={"reviewed": reviewed}
    )
    assert response.status_code == 200, response.text
    assert foreign["id"] not in response.text
    assert await _review(client, tenant.owner) == []
    assert [row["id"] for row in await _review(client, tenant.governor)] == [foreign["id"]]


@BULK
async def test_bulk_keeps_parent_and_child_decisions_in_the_same_review(
    client: httpx.AsyncClient, tenant: TenantFixture, operation: str
) -> None:
    await _propose(client, tenant, "Plant")
    child = await propose_concept(client, tenant, tenant.builder, "Line", parent_label="Plant")
    assert child.status_code == 202, child.text
    reviewed = await _review(client, tenant.governor)
    assert sorted(row["ready"] for row in reviewed) == [False, True]
    response = await client.post(
        f"/proposals/{operation}", headers=tenant.governor.headers, json={"reviewed": reviewed}
    )
    assert response.status_code == 200, response.text
    result = "approved" if operation == "approve-all" else "rejected"
    assert response.json()[result] == 2
    assert await _review(client, tenant.governor) == []


@BULK
async def test_bulk_requires_a_new_review_when_four_eyes_changes_decision_rights(
    client: httpx.AsyncClient, tenant: TenantFixture, operation: str
) -> None:
    own = await propose_concept(client, tenant, tenant.owner, "Kiln", tenant.root_id)
    assert own.status_code == 202, own.text
    await _propose(client, tenant, "Furnace")
    before = await _review(client, tenant.owner)
    assert len(before) == 2 and all(row["canDecide"] for row in before)

    await configure(tenant, two_approvers=True)
    path = f"/proposals/{operation}"
    refused = await client.post(path, headers=tenant.owner.headers, json={"reviewed": before})
    assert refused.status_code == 409, refused.text
    assert refused.json()["code"] == "proposal_queue_changed"

    current = await _review(client, tenant.owner)
    assert sorted(row["canDecide"] for row in current) == [False, True]
    allowed = [row for row in current if row["canDecide"]]
    partial = await client.post(path, headers=tenant.owner.headers, json={"reviewed": allowed})
    assert partial.status_code == 409, partial.text

    result = await client.post(path, headers=tenant.owner.headers, json={"reviewed": current})
    assert result.status_code == 200, result.text
    key = "approved" if operation == "approve-all" else "rejected"
    assert result.json()[key] == 1
    (remaining,) = await _review(client, tenant.owner)
    assert remaining["id"] == own.json()["id"]
    assert remaining["canDecide"] is False
