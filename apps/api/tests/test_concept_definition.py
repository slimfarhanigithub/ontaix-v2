"""The definition of a concept: given by the proposal that creates it, changed or cleared by an
`edit_definition` change proposal, and written on approval only."""

from __future__ import annotations

import uuid

import httpx
import pytest
from sqlalchemy import select

from app.models.storage.outbox import Outbox
from tests.conftest import TenantFixture
from tests.contract_answers import assert_answer

pytestmark = pytest.mark.asyncio(loop_scope="session")

MEANING = "A business that buys from us under a signed contract."


async def propose(client: httpx.AsyncClient, tenant: TenantFixture, draft: dict) -> httpx.Response:
    return await client.post("/proposals", json=draft, headers=tenant.builder.headers)


async def approve(client: httpx.AsyncClient, tenant: TenantFixture, proposal_id: str) -> dict:
    decided = await client.post(
        f"/proposals/{proposal_id}/approve", headers=tenant.governor.headers
    )
    assert decided.status_code == 200, decided.text
    return decided.json()


async def read_concept(client: httpx.AsyncClient, tenant: TenantFixture, concept_id: str) -> dict:
    response = await client.get(f"/concepts/{concept_id}", headers=tenant.builder.headers)
    return assert_answer("get", "/v1/concepts/{conceptId}", response)


def concept_draft(tenant: TenantFixture, label: str, **extra: object) -> dict:
    return {
        "type": "concept",
        "companyId": str(tenant.company_id),
        "parentId": str(tenant.root_id),
        "label": label,
        "domainKey": "sales",
        **extra,
    }


async def approved_concept(
    client: httpx.AsyncClient, tenant: TenantFixture, label: str, **extra: object
) -> str:
    created = await propose(client, tenant, concept_draft(tenant, label, **extra))
    assert created.status_code == 202, created.text
    await approve(client, tenant, created.json()["id"])
    return created.json()["conceptId"]


def edit(concept_id: str, definition: str | None) -> dict:
    return {
        "type": "change",
        "changeKind": "edit_definition",
        "payload": {"conceptId": concept_id, "definition": definition},
    }


# proves: US-020/C2
# proves: FR-MOD-06 [part]
async def test_a_concept_proposed_with_a_definition_holds_it_once_approved(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    created = await propose(client, tenant, concept_draft(tenant, "Customer", definition=MEANING))
    assert created.status_code == 202, created.text
    concept_id = created.json()["conceptId"]

    before = await read_concept(client, tenant, concept_id)
    decided = await approve(client, tenant, created.json()["id"])
    after = await read_concept(client, tenant, concept_id)

    assert before["definition"] is None
    assert after["definition"] == MEANING
    assert decided["artefacts"]["concepts"][0]["definition"] == MEANING


# proves: US-020/C2
# proves: FR-MOD-06 [part]
async def test_a_specialisation_proposed_with_a_definition_holds_it_once_approved(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    parent = await approved_concept(client, tenant, "Client")
    created = await propose(
        client,
        tenant,
        {
            "type": "spec",
            "companyId": str(tenant.company_id),
            "parentId": parent,
            "label": "Key client",
            "domainKey": "sales",
            "definition": "A client with a framework agreement.",
        },
    )
    assert created.status_code == 202, created.text

    await approve(client, tenant, created.json()["id"])

    spec = await read_concept(client, tenant, created.json()["conceptId"])
    assert spec["definition"] == "A client with a framework agreement."
    assert spec["rule"] in (None, "")


# proves: US-020/C4
# proves: FR-MOD-06 FR-MOD-02 [part]
async def test_a_definition_changes_and_clears_on_approval_only_with_an_audit_and_an_event(
    client: httpx.AsyncClient, tenant: TenantFixture, session
) -> None:
    concept_id = await approved_concept(client, tenant, "Order")
    assert (await read_concept(client, tenant, concept_id))["definition"] is None

    proposed = await propose(client, tenant, edit(concept_id, MEANING))
    assert proposed.status_code == 202, proposed.text
    assert proposed.json()["changeKind"] == "edit_definition"
    assert proposed.json()["draftedBy"] == "person"
    pending = await read_concept(client, tenant, concept_id)
    decided = await approve(client, tenant, proposed.json()["id"])
    changed = await read_concept(client, tenant, concept_id)

    assert pending["definition"] is None
    assert changed["definition"] == MEANING
    assert decided["audit"] is not None
    assert decided["audit"]["proposalId"] == proposed.json()["id"]
    events = (
        await session.scalars(
            select(Outbox).where(
                Outbox.tenant_id == tenant.tenant_id,
                Outbox.aggregate == "concept",
                Outbox.action == "changed",
            )
        )
    ).all()
    assert any(
        e.payload["fields"] == ["definition"] and e.payload["concept"]["definition"] == MEANING
        for e in events
    )

    cleared = await propose(client, tenant, edit(concept_id, None))
    assert cleared.status_code == 202, cleared.text
    await approve(client, tenant, cleared.json()["id"])
    assert (await read_concept(client, tenant, concept_id))["definition"] is None


# proves: US-020/C4
async def test_a_definition_change_that_changes_nothing_or_is_blank_is_refused(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept_id = await approved_concept(client, tenant, "Invoice", definition=MEANING)

    same = await propose(client, tenant, edit(concept_id, MEANING))
    blank = await propose(client, tenant, edit(concept_id, "   "))
    too_long = await propose(client, tenant, edit(concept_id, "x" * 2001))
    unknown = await propose(client, tenant, edit(str(uuid.uuid4()), MEANING))
    blank_draft = await propose(client, tenant, concept_draft(tenant, "Quote", definition="  "))

    assert same.status_code == 422 and same.json()["code"] == "validation_failed"
    padded = await propose(client, tenant, edit(concept_id, f"  {MEANING} "))
    assert padded.status_code == 422 and padded.json()["code"] == "validation_failed"
    assert blank.status_code == 422
    assert too_long.status_code == 422
    assert unknown.status_code == 404
    assert blank_draft.status_code == 422


# proves: US-020/C4
async def test_clearing_a_definition_that_is_already_absent_is_refused(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept_id = await approved_concept(client, tenant, "Supplier")

    cleared = await propose(client, tenant, edit(concept_id, None))

    assert cleared.status_code == 422 and cleared.json()["code"] == "validation_failed"


# proves: US-022/C1 [part]
async def test_a_definition_proposal_serves_what_it_changes_on_every_answer(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept_id = await approved_concept(client, tenant, "Shipment")

    created = await propose(client, tenant, edit(concept_id, MEANING))
    body = assert_answer("post", "/v1/proposals", created)
    read = assert_answer(
        "get",
        "/v1/proposals/{proposalId}",
        await client.get(f"/proposals/{body['id']}", headers=tenant.builder.headers),
    )
    listed = assert_answer(
        "get", "/v1/proposals", await client.get("/proposals", headers=tenant.builder.headers)
    )
    decided = await approve(client, tenant, body["id"])

    expected = {
        "kind": "edit_definition",
        "conceptId": concept_id,
        "conceptLabel": "Shipment",
        "before": None,
        "after": MEANING,
    }
    [in_list] = [p for p in listed["items"] if p["id"] == body["id"]]
    for answer in (body, read, in_list, decided["proposal"]):
        assert answer["change"] == expected
        assert answer["conceptId"] == concept_id


# proves: US-022/C1 [part]
async def test_a_definition_change_keeps_the_definition_its_proposer_saw(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept_id = await approved_concept(client, tenant, "Carrier", definition=MEANING)

    cleared = await propose(client, tenant, edit(concept_id, None))
    assert cleared.status_code == 202, cleared.text
    replaced = await propose(client, tenant, edit(concept_id, "A firm that moves our goods."))
    assert replaced.status_code == 202, replaced.text

    assert cleared.json()["change"] == {
        "kind": "edit_definition",
        "conceptId": concept_id,
        "conceptLabel": "Carrier",
        "before": MEANING,
        "after": None,
    }
    assert replaced.json()["change"]["before"] == MEANING
    assert replaced.json()["change"]["after"] == "A firm that moves our goods."


# proves: US-022/C1 [part]
async def test_other_proposals_serve_no_change(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept_id = await approved_concept(client, tenant, "Warehouse")

    created = await propose(client, tenant, concept_draft(tenant, "Depot"))
    renamed = await propose(
        client,
        tenant,
        {
            "type": "change",
            "changeKind": "rename",
            "payload": {"conceptId": concept_id, "newLabel": "Store"},
        },
    )

    assert created.status_code == 202 and renamed.status_code == 202, renamed.text
    assert created.json()["change"] is None
    assert renamed.json()["change"] is None
    assert renamed.json()["conceptId"] is None


# proves: US-022/C1 [part]
async def test_approval_is_refused_when_the_definition_changed_since_the_proposal(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept_id = await approved_concept(client, tenant, "Route")
    first = await propose(client, tenant, edit(concept_id, MEANING))
    second = await propose(client, tenant, edit(concept_id, "A path between two depots."))
    assert first.status_code == 202 and second.status_code == 202, second.text

    await approve(client, tenant, first.json()["id"])
    refused = await client.post(
        f"/proposals/{second.json()['id']}/approve", headers=tenant.governor.headers
    )
    still = await client.get(f"/proposals/{second.json()['id']}", headers=tenant.builder.headers)

    assert refused.status_code == 409 and refused.json()["code"] == "definition_changed"
    assert still.json()["state"] == "pending"
    assert still.json()["change"]["before"] is None
    assert (await read_concept(client, tenant, concept_id))["definition"] == MEANING


# proves: US-022/C1 [part]
async def test_approve_all_leaves_a_definition_change_whose_definition_changed(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept_id = await approved_concept(client, tenant, "Pallet")
    first = await propose(client, tenant, edit(concept_id, MEANING))
    second = await propose(client, tenant, edit(concept_id, "A platform that carries goods."))
    assert first.status_code == 202 and second.status_code == 202, second.text

    bulk = await client.post("/proposals/approve-all", headers=tenant.governor.headers)

    assert bulk.status_code == 200, bulk.text
    states = {}
    for p in (first, second):
        read = await client.get(f"/proposals/{p.json()['id']}", headers=tenant.builder.headers)
        states[p.json()["change"]["after"]] = read.json()["state"]
    assert sorted(states.values()) == ["approved", "pending"]
    [applied] = [after for after, state in states.items() if state == "approved"]
    assert (await read_concept(client, tenant, concept_id))["definition"] == applied


async def test_proposal_events_carry_the_change_without_decision_or_evidence(
    client: httpx.AsyncClient, tenant: TenantFixture, session
) -> None:
    concept_id = await approved_concept(client, tenant, "Dock")
    proposed = await propose(client, tenant, edit(concept_id, MEANING))
    assert proposed.status_code == 202, proposed.text
    await approve(client, tenant, proposed.json()["id"])

    events = (
        await session.scalars(
            select(Outbox).where(
                Outbox.tenant_id == tenant.tenant_id, Outbox.aggregate == "proposal"
            )
        )
    ).all()
    carried = [
        e.payload["proposal"]
        for e in events
        if e.payload.get("proposal", {}).get("id") == proposed.json()["id"]
    ]

    assert len(carried) >= 2
    for proposal in carried:
        assert proposal["change"] == {
            "kind": "edit_definition",
            "conceptId": concept_id,
            "conceptLabel": "Dock",
            "before": None,
            "after": MEANING,
        }
        assert proposal["conceptId"] == concept_id
        assert "decision" not in proposal and "evidence" not in proposal


# proves: US-020/C2
async def test_the_scene_serves_the_definition(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept_id = await approved_concept(client, tenant, "Contract", definition=MEANING)

    scene = await client.get("/scene", headers=tenant.builder.headers)

    assert scene.status_code == 200, scene.text
    [node] = [n for n in scene.json()["nodes"] if n["id"] == concept_id]
    assert node["definition"] == MEANING
