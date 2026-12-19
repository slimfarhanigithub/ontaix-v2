"""A property of a concept changed or removed by an `edit_property` or `remove_property` change
proposal: checked when it is proposed, stored with the property its proposer saw, and applied on
approval only."""

from __future__ import annotations

import uuid

import httpx
import pytest
from sqlalchemy import select, text

from app.clients import db_client
from app.models.storage.outbox import Outbox
from tests.conftest import Persona, TenantFixture
from tests.contract_answers import assert_answer
from tests.test_teach_extraction import configure

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def execute(sql: str, **params: object) -> None:
    async with db_client.get_platform_session_factory()() as s:
        await s.execute(text(sql), params)
        await s.commit()


async def attribute_rows(attribute_id: str) -> list[dict]:
    async with db_client.get_platform_session_factory()() as s:
        result = await s.execute(
            text("SELECT name, type::text AS type FROM ontaix.attribute WHERE id = :id"),
            {"id": attribute_id},
        )
        return [dict(r._mapping) for r in result]


async def propose(client: httpx.AsyncClient, persona: Persona, draft: dict) -> httpx.Response:
    return await client.post("/proposals", json=draft, headers=persona.headers)


async def approve(client: httpx.AsyncClient, persona: Persona, proposal_id: str) -> httpx.Response:
    return await client.post(f"/proposals/{proposal_id}/approve", headers=persona.headers)


async def approved_concept(client: httpx.AsyncClient, tenant: TenantFixture, label: str) -> str:
    created = await propose(
        client,
        tenant.builder,
        {
            "type": "concept",
            "companyId": str(tenant.company_id),
            "parentId": str(tenant.root_id),
            "label": label,
            "domainKey": "sales",
        },
    )
    assert created.status_code == 202, created.text
    assert (await approve(client, tenant.governor, created.json()["id"])).status_code == 200
    return created.json()["conceptId"]


async def proposed_property(
    client: httpx.AsyncClient,
    tenant: TenantFixture,
    concept_id: str,
    name: str,
    attribute_type: str = "text",
    value: str | None = None,
) -> dict:
    draft = {
        "type": "attr",
        "conceptId": concept_id,
        "name": name,
        "attributeType": attribute_type,
    }
    if value is not None:
        draft["value"] = value
    created = await propose(client, tenant.builder, draft)
    assert created.status_code == 202, created.text
    return created.json()


async def approved_property(
    client: httpx.AsyncClient,
    tenant: TenantFixture,
    concept_id: str,
    name: str,
    attribute_type: str = "text",
    value: str | None = None,
) -> str:
    proposal = await proposed_property(client, tenant, concept_id, name, attribute_type, value)
    assert (await approve(client, tenant.governor, proposal["id"])).status_code == 200
    return proposal["attributeId"]


async def read_property(attribute_id: str) -> dict | None:
    found = await attribute_rows(attribute_id)
    return found[0] if found else None


async def read_concept(client: httpx.AsyncClient, tenant: TenantFixture, concept_id: str) -> dict:
    response = await client.get(f"/concepts/{concept_id}", headers=tenant.builder.headers)
    return assert_answer("get", "/v1/concepts/{conceptId}", response)


async def read_proposal(client: httpx.AsyncClient, tenant: TenantFixture, proposal_id: str) -> dict:
    response = await client.get(f"/proposals/{proposal_id}", headers=tenant.builder.headers)
    return assert_answer("get", "/v1/proposals/{proposalId}", response)


def edit(attribute_id: str, **payload: object) -> dict:
    return {
        "type": "change",
        "changeKind": "edit_property",
        "payload": {"attributeId": attribute_id, **payload},
    }


def remove(attribute_id: str) -> dict:
    return {
        "type": "change",
        "changeKind": "remove_property",
        "payload": {"attributeId": attribute_id},
    }


async def insert_read_property(tenant: TenantFixture, concept_id: str, name: str) -> str:
    """A property read from a bound source, as the bindings module writes it."""
    attribute_id = str(uuid.uuid4())
    await execute(
        "INSERT INTO ontaix.attribute (id, tenant_id, concept_id, name, type, col, fill, state)"
        " VALUES (:id, :t, :c, :name, 'id', 'dbo.customer.id', 90, 'approved')",
        id=attribute_id,
        t=tenant.tenant_id,
        c=concept_id,
        name=name,
    )
    return attribute_id


async def concept_events(session, tenant: TenantFixture) -> list[Outbox]:
    return list(
        (
            await session.scalars(
                select(Outbox).where(
                    Outbox.tenant_id == tenant.tenant_id,
                    Outbox.aggregate == "concept",
                    Outbox.action == "changed",
                )
            )
        ).all()
    )


# proves: US-020/C4 [part]
async def test_the_database_knows_both_property_change_kinds(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    async with db_client.get_platform_session_factory()() as s:
        kinds = set(
            (await s.execute(text("SELECT unnest(enum_range(NULL::ontaix.change_kind))::text")))
            .scalars()
            .all()
        )

    assert {"edit_property", "remove_property"} <= kinds


# proves: US-020/C4 [part]
# proves: FR-MOD-02 [part]
async def test_a_declared_property_is_renamed_and_retyped_on_approval_with_an_audit_and_an_event(
    client: httpx.AsyncClient, tenant: TenantFixture, session
) -> None:
    concept_id = await approved_concept(client, tenant, "Customer")
    attribute_id = await approved_property(client, tenant, concept_id, "segment")

    proposed = await propose(
        client, tenant.builder, edit(attribute_id, propertyName="Tier", attributeType="number")
    )
    body = assert_answer("post", "/v1/proposals", proposed)
    pending = await read_property(attribute_id)
    decided = await approve(client, tenant.governor, body["id"])
    decided_body = assert_answer("post", "/v1/proposals/{proposalId}/approve", decided)
    applied = await read_property(attribute_id)

    assert body["changeKind"] == "edit_property"
    assert body["state"] == "pending"
    assert pending == {"name": "segment", "type": "text"}
    assert applied == {"name": "tier", "type": "number"}
    assert decided_body["proposal"]["state"] == "approved"
    assert decided_body["audit"]["proposalId"] == body["id"]
    [concept] = decided_body["artefacts"]["concepts"]
    assert [(a["id"], a["name"], a["type"]) for a in concept["attributes"]] == [
        (attribute_id, "tier", "number")
    ]
    events = await concept_events(session, tenant)
    assert any(
        e.payload["fields"] == ["attributes"]
        and e.payload["proposalId"] == body["id"]
        and e.payload["concept"]["attributes"][0]["name"] == "tier"
        for e in events
    )


# proves: US-020/C4 [part]
async def test_a_property_change_serves_what_it_changes_on_every_answer(
    client: httpx.AsyncClient, tenant: TenantFixture, session
) -> None:
    concept_id = await approved_concept(client, tenant, "Shipment")
    attribute_id = await approved_property(client, tenant, concept_id, "weight", "number")

    created = await propose(client, tenant.builder, edit(attribute_id, propertyName="mass"))
    body = assert_answer("post", "/v1/proposals", created)
    read = await read_proposal(client, tenant, body["id"])
    listed = assert_answer(
        "get", "/v1/proposals", await client.get("/proposals", headers=tenant.builder.headers)
    )
    decided = await approve(client, tenant.governor, body["id"])
    assert decided.status_code == 200, decided.text

    expected = {
        "kind": "edit_property",
        "conceptId": concept_id,
        "conceptLabel": "Shipment",
        "attributeId": attribute_id,
        "before": {"name": "weight", "type": "number"},
        "after": {"name": "mass", "type": "number"},
    }
    [in_list] = [p for p in listed["items"] if p["id"] == body["id"]]
    for answer in (body, read, in_list, decided.json()["proposal"]):
        assert answer["change"] == expected
        assert answer["conceptId"] == concept_id
        assert answer["attributeId"] == attribute_id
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
        if e.payload.get("proposal", {}).get("id") == body["id"]
    ]
    assert len(carried) >= 2
    assert all(p["change"] == expected for p in carried)


# proves: US-020/C4 [part]
# proves: FR-MOD-02 [part]
async def test_a_removed_property_leaves_the_model_on_approval_only(
    client: httpx.AsyncClient, tenant: TenantFixture, session
) -> None:
    concept_id = await approved_concept(client, tenant, "Invoice")
    kept = await approved_property(client, tenant, concept_id, "number", "id")
    attribute_id = await approved_property(client, tenant, concept_id, "discount", "number")

    proposed = await propose(client, tenant.builder, remove(attribute_id))
    body = assert_answer("post", "/v1/proposals", proposed)
    pending = await read_property(attribute_id)
    decided = await approve(client, tenant.governor, body["id"])
    decided_body = assert_answer("post", "/v1/proposals/{proposalId}/approve", decided)

    assert body["change"] == {
        "kind": "remove_property",
        "conceptId": concept_id,
        "conceptLabel": "Invoice",
        "attributeId": attribute_id,
        "before": {"name": "discount", "type": "number"},
        "after": None,
    }
    assert pending == {"name": "discount", "type": "number"}
    assert await read_property(attribute_id) is None
    assert await read_property(kept) is not None
    concept = await read_concept(client, tenant, concept_id)
    assert [a["id"] for a in concept["attributes"]] == [kept]
    assert decided_body["proposal"]["change"]["before"] == {"name": "discount", "type": "number"}
    assert decided_body["audit"]["proposalId"] == body["id"]
    assert any(
        e.payload["fields"] == ["attributes"] and e.payload["proposalId"] == body["id"]
        for e in await concept_events(session, tenant)
    )


# proves: US-020/C4 [part]
async def test_a_rejected_property_change_leaves_the_property_as_it_was(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept_id = await approved_concept(client, tenant, "Carrier")
    attribute_id = await approved_property(client, tenant, concept_id, "licence")

    removal = await propose(client, tenant.builder, remove(attribute_id))
    assert removal.status_code == 202, removal.text
    rejected = await client.post(
        f"/proposals/{removal.json()['id']}/reject", json={}, headers=tenant.governor.headers
    )

    assert rejected.status_code == 200, rejected.text
    assert await read_property(attribute_id) == {"name": "licence", "type": "text"}


# proves: US-020/C4 [part]
async def test_a_property_change_is_refused_when_it_is_not_a_change_of_an_approved_property(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept_id = await approved_concept(client, tenant, "Order")
    attribute_id = await approved_property(client, tenant, concept_id, "channel")
    await approved_property(client, tenant, concept_id, "priority", "number")
    still_proposed = await proposed_property(client, tenant, concept_id, "region")

    answers = {
        "no attribute": await propose(
            client,
            tenant.builder,
            {"type": "change", "changeKind": "remove_property", "payload": {}},
        ),
        "nothing given": await propose(client, tenant.builder, edit(attribute_id)),
        "same name": await propose(
            client, tenant.builder, edit(attribute_id, propertyName="channel")
        ),
        "same name and type": await propose(
            client,
            tenant.builder,
            edit(attribute_id, propertyName=" channel ", attributeType="text"),
        ),
        "same type": await propose(
            client, tenant.builder, edit(attribute_id, attributeType="text")
        ),
        "blank name": await propose(client, tenant.builder, edit(attribute_id, propertyName="  ")),
        "long name": await propose(
            client, tenant.builder, edit(attribute_id, propertyName="x" * 81)
        ),
        "reference": await propose(client, tenant.builder, edit(attribute_id, attributeType="ref")),
        "proposed edit": await propose(
            client, tenant.builder, edit(still_proposed["attributeId"], propertyName="area")
        ),
        "proposed removal": await propose(
            client, tenant.builder, remove(still_proposed["attributeId"])
        ),
    }
    unknown = await propose(client, tenant.builder, remove(str(uuid.uuid4())))
    taken = await propose(client, tenant.builder, edit(attribute_id, propertyName="Priority"))
    taken_by_proposed = await propose(
        client, tenant.builder, edit(attribute_id, propertyName="region")
    )
    longest = await propose(client, tenant.builder, edit(attribute_id, propertyName="y" * 80))

    for case, answer in answers.items():
        assert answer.status_code == 422, (case, answer.text)
        assert answer.json()["code"] == "validation_failed", case
    assert unknown.status_code == 404 and unknown.json()["code"] == "not_found"
    assert taken.status_code == 409 and taken.json()["code"] == "duplicate_label"
    assert taken_by_proposed.status_code == 409
    assert taken_by_proposed.json()["code"] == "duplicate_label"
    assert longest.status_code == 202, longest.text
    assert await read_property(attribute_id) == {"name": "channel", "type": "text"}


# proves: US-020/C4 [part]
async def test_only_a_declared_property_changes_type(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept_id = await approved_concept(client, tenant, "Account")
    taught = await approved_property(client, tenant, concept_id, "billing", "text", "monthly")
    read = await insert_read_property(tenant, concept_id, "Account id")

    taught_type = await propose(client, tenant.builder, edit(taught, attributeType="number"))
    read_type = await propose(client, tenant.builder, edit(read, attributeType="text"))
    read_rename = await propose(client, tenant.builder, edit(read, propertyName="account number"))
    taught_rename = await propose(client, tenant.builder, edit(taught, propertyName="invoicing"))

    assert taught_type.status_code == 422 and taught_type.json()["code"] == "validation_failed"
    assert read_type.status_code == 422 and read_type.json()["code"] == "validation_failed"
    assert read_rename.status_code == 202, read_rename.text
    assert read_rename.json()["change"]["after"] == {"name": "account number", "type": "id"}
    assert taught_rename.status_code == 202, taught_rename.text
    decided = await approve(client, tenant.governor, read_rename.json()["id"])
    assert decided.status_code == 200, decided.text
    assert await read_property(read) == {"name": "account number", "type": "id"}


# proves: US-020/C4 [part]
async def test_approval_is_refused_when_the_property_changed_since_the_proposal(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept_id = await approved_concept(client, tenant, "Route")
    attribute_id = await approved_property(client, tenant, concept_id, "length", "number")
    proposed = await propose(client, tenant.builder, edit(attribute_id, propertyName="distance"))
    assert proposed.status_code == 202, proposed.text
    # Another writer of the model changes the property after the proposal was made.
    await execute("UPDATE ontaix.attribute SET name = 'span' WHERE id = :id", id=attribute_id)

    refused = await approve(client, tenant.governor, proposed.json()["id"])
    bulk = await client.post("/proposals/approve-all", headers=tenant.governor.headers)
    still = await read_proposal(client, tenant, proposed.json()["id"])

    assert refused.status_code == 409 and refused.json()["code"] == "property_changed"
    assert bulk.status_code == 200, bulk.text
    assert bulk.json()["approved"] == 0
    assert bulk.json()["remaining"] == 1
    assert bulk.json()["caption"] == "Approved: 0"
    assert still["state"] == "pending"
    assert still["change"]["before"] == {"name": "length", "type": "number"}
    assert await read_property(attribute_id) == {"name": "span", "type": "number"}


# proves: US-020/C4 [part]
async def test_approval_of_a_removal_is_refused_when_the_property_is_gone(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept_id = await approved_concept(client, tenant, "Depot")
    attribute_id = await approved_property(client, tenant, concept_id, "capacity", "number")
    proposed = await propose(client, tenant.builder, remove(attribute_id))
    assert proposed.status_code == 202, proposed.text
    await execute("DELETE FROM ontaix.attribute WHERE id = :id", id=attribute_id)

    refused = await approve(client, tenant.governor, proposed.json()["id"])

    assert refused.status_code == 409 and refused.json()["code"] == "property_changed"
    assert (await read_proposal(client, tenant, proposed.json()["id"]))["state"] == "pending"


# proves: US-020/C4 [part]
async def test_a_second_change_of_a_property_with_an_open_one_is_refused_when_proposed(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept_id = await approved_concept(client, tenant, "Broker")
    attribute_id = await approved_property(client, tenant, concept_id, "fee", "number")
    renamed = await propose(client, tenant.builder, edit(attribute_id, propertyName="commission"))
    assert renamed.status_code == 202, renamed.text

    second_edit = await propose(client, tenant.builder, edit(attribute_id, attributeType="text"))
    removal = await propose(client, tenant.builder, remove(attribute_id))
    other = await approved_property(client, tenant, concept_id, "region")
    elsewhere = await propose(client, tenant.builder, remove(other))

    named = [{"field": f"proposal:{renamed.json()['id']}", "message": renamed.json()["title"]}]
    for answer in (second_edit, removal):
        assert answer.status_code == 409 and answer.json()["code"] == "property_in_use"
        assert answer.json()["errors"] == named
    assert elsewhere.status_code == 202, elsewhere.text

    rejected = await client.post(
        f"/proposals/{renamed.json()['id']}/reject", json={}, headers=tenant.governor.headers
    )
    assert rejected.status_code == 200, rejected.text
    again = await propose(client, tenant.builder, remove(attribute_id))
    assert again.status_code == 202, again.text


async def copy_proposal(proposal_id: str) -> str:
    """A second open proposal on the same property, as another writer could store it."""
    async with db_client.get_platform_session_factory()() as s:
        copied = await s.scalar(
            text(
                "INSERT INTO ontaix.proposal (tenant_id, type, change_kind, state, title, color,"
                " company_id, domain_product_id, deps, html, why, caption, payload,"
                " proposer_kind, proposer_user_id, origin)"
                " SELECT tenant_id, type, 'remove_property', state, 'Remove ' || title, color,"
                " company_id, domain_product_id, deps, html, why, caption, payload,"
                " proposer_kind, proposer_user_id, origin"
                " FROM ontaix.proposal WHERE id = :id RETURNING id"
            ),
            {"id": proposal_id},
        )
        await s.commit()
    return str(copied)


# proves: US-020/C4 [part]
async def test_a_property_named_by_another_open_proposal_is_in_use_at_approval(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept_id = await approved_concept(client, tenant, "Supplier")
    attribute_id = await approved_property(client, tenant, concept_id, "rating", "number")
    renamed = await propose(client, tenant.builder, edit(attribute_id, propertyName="score"))
    assert renamed.status_code == 202, renamed.text
    removed_id = await copy_proposal(renamed.json()["id"])
    removed = await read_proposal(client, tenant, removed_id)

    refused = await approve(client, tenant.governor, renamed.json()["id"])
    bulk = await client.post("/proposals/approve-all", headers=tenant.governor.headers)
    states = [
        (await read_proposal(client, tenant, pid))["state"]
        for pid in (renamed.json()["id"], removed_id)
    ]

    assert refused.status_code == 409 and refused.json()["code"] == "property_in_use"
    assert refused.json()["errors"] == [
        {"field": f"proposal:{removed_id}", "message": removed["title"]}
    ]
    assert bulk.status_code == 200, bulk.text
    assert states == ["pending", "pending"]
    assert await read_property(attribute_id) == {"name": "rating", "type": "number"}

    rejected = await client.post(
        f"/proposals/{removed_id}/reject", json={}, headers=tenant.governor.headers
    )
    assert rejected.status_code == 200, rejected.text
    applied = await approve(client, tenant.governor, renamed.json()["id"])
    assert applied.status_code == 200, applied.text
    assert await read_property(attribute_id) == {"name": "score", "type": "number"}


# proves: US-020/C4 [part]
# proves: FR-MOD-04 [part]
async def test_under_four_eyes_a_property_change_needs_two_approvers_other_than_its_proposer(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept_id = await approved_concept(client, tenant, "Machine")
    attribute_id = await approved_property(client, tenant, concept_id, "power", "number")
    await configure(tenant, two_approvers=True)
    proposed = await propose(client, tenant.owner, remove(attribute_id))
    assert proposed.status_code == 202, proposed.text
    proposal_id = proposed.json()["id"]

    own = await approve(client, tenant.owner, proposal_id)
    first = await approve(client, tenant.governor, proposal_id)
    halfway = await read_property(attribute_id)
    second = await client.post(
        f"/proposals/{proposal_id}/second-approve", headers=tenant.second_governor.headers
    )

    assert own.status_code == 409 and own.json()["code"] == "own_proposal"
    assert first.status_code == 200, first.text
    assert first.json()["proposal"]["state"] == "half_approved"
    assert halfway == {"name": "power", "type": "number"}
    assert second.status_code == 200, second.text
    assert second.json()["proposal"]["state"] == "approved"
    assert await read_property(attribute_id) is None


# proves: US-020/C4 [part]
async def test_deleting_the_concept_rejects_an_open_property_change(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept_id = await approved_concept(client, tenant, "Pallet")
    attribute_id = await approved_property(client, tenant, concept_id, "height", "number")
    renamed = await propose(client, tenant.builder, edit(attribute_id, propertyName="tall"))
    deletion = await propose(
        client,
        tenant.builder,
        {"type": "change", "changeKind": "delete_concept", "payload": {"conceptId": concept_id}},
    )
    assert renamed.status_code == 202 and deletion.status_code == 202, deletion.text

    decided = await approve(client, tenant.governor, deletion.json()["id"])

    assert decided.status_code == 200, decided.text
    assert renamed.json()["id"] in [c["id"] for c in decided.json()["cascaded"]]


async def test_bulk_approval_counts_the_property_change_rejected_by_a_deletion(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept_id = await approved_concept(client, tenant, "Pallet")
    attribute_id = await approved_property(client, tenant, concept_id, "height", "number")
    renamed = await propose(client, tenant.builder, edit(attribute_id, propertyName="tall"))
    assert renamed.status_code == 202, renamed.text
    # The stale edit stays pending until the deletion rejects it.
    await execute("UPDATE ontaix.attribute SET name = 'span' WHERE id = :id", id=attribute_id)
    deletion = await propose(
        client,
        tenant.builder,
        {"type": "change", "changeKind": "delete_concept", "payload": {"conceptId": concept_id}},
    )
    assert deletion.status_code == 202, deletion.text

    response = await client.post("/proposals/approve-all", headers=tenant.governor.headers)

    assert response.status_code == 200, response.text
    assert (await read_proposal(client, tenant, deletion.json()["id"]))["state"] == "approved"
    assert (await read_proposal(client, tenant, renamed.json()["id"]))["state"] == "rejected"
    result = response.json()
    assert (result["approved"], result["rejected"], result["remaining"]) == (1, 1, 0)
    assert result["caption"] == "Approved: 1 · Rejected: 1"


# proves: US-020/C4 [part]
async def test_approval_is_refused_when_the_new_name_was_taken_meanwhile(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept_id = await approved_concept(client, tenant, "Vendor")
    attribute_id = await approved_property(client, tenant, concept_id, "rating", "number")
    renamed = await propose(client, tenant.builder, edit(attribute_id, propertyName="score"))
    assert renamed.status_code == 202, renamed.text
    await approved_property(client, tenant, concept_id, "Score", "number")

    refused = await approve(client, tenant.governor, renamed.json()["id"])
    bulk = await client.post("/proposals/approve-all", headers=tenant.governor.headers)
    still = await read_proposal(client, tenant, renamed.json()["id"])

    assert refused.status_code == 409 and refused.json()["code"] == "duplicate_label"
    assert bulk.status_code == 200, bulk.text
    assert still["state"] == "pending"
    assert await read_property(attribute_id) == {"name": "rating", "type": "number"}
