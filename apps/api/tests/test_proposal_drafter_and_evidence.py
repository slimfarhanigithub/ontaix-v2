"""Who drafted a proposal, what it was drafted from, and whether the caller may decide it.

Every draft of a parse carries `draftSource`, the server's record of who drafted it and the
sentence it came from; the batch sets `draftedBy` and `evidence` from the record and the
checked sentence, never from the client. Each proposal answer carries the caller's `decision`,
built by the same check as approve.
"""

from __future__ import annotations

import copy
import uuid

import httpx
import pytest
from sqlalchemy import text

from app.clients import db_client
from app.models.storage.base import RoleName, ScopeKind
from app.services import draft_source_service
from tests.conftest import Persona, TenantFixture
from tests.contract_answers import assert_answer
from tests.llm_fakes import FakeLlmClient, recorded
from tests.scoped_users import scoped_user
from tests.test_teach_extraction import FIRST, add_company, configure

pytestmark = pytest.mark.asyncio(loop_scope="session")

TYPED = "In sales, a customer places orders."


async def parse(
    client: httpx.AsyncClient,
    tenant: TenantFixture,
    sentence: str,
    company_id: uuid.UUID | None = None,
    persona: Persona | None = None,
) -> dict:
    response = await client.post(
        "/teach/parse",
        json={"companyId": str(company_id or tenant.company_id), "text": sentence},
        headers=(persona or tenant.builder).headers,
    )
    assert response.status_code == 200, response.text
    return response.json()


async def batch(
    client: httpx.AsyncClient, tenant: TenantFixture, drafts: list[dict], persona=None
) -> httpx.Response:
    return await client.post(
        "/proposals/batch", json={"drafts": drafts}, headers=(persona or tenant.builder).headers
    )


async def rows(sql: str, **params: object) -> list[dict]:
    async with db_client.get_platform_session_factory()() as s:
        result = await s.execute(text(sql), params)
        return [dict(r._mapping) for r in result]


async def execute(sql: str, **params: object) -> None:
    async with db_client.get_platform_session_factory()() as s:
        await s.execute(text(sql), params)
        await s.commit()


async def proposal_count(tenant: TenantFixture) -> int:
    [row] = await rows(
        "SELECT count(*) AS n FROM ontaix.proposal WHERE tenant_id = :t", t=tenant.tenant_id
    )
    return row["n"]


async def propose_concept(
    client: httpx.AsyncClient, tenant: TenantFixture, label: str, domain_key: str = "production"
) -> dict:
    response = await client.post(
        "/concepts",
        json={
            "type": "concept",
            "companyId": str(tenant.company_id),
            "parentId": str(tenant.root_id),
            "label": label,
            "domainKey": domain_key,
            "action": "operates",
        },
        headers=tenant.builder.headers,
    )
    assert response.status_code == 202, response.text
    return response.json()


# proves: US-022/C1
async def test_a_proposal_written_in_a_form_is_drafted_by_the_person_with_no_evidence(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    proposal = await propose_concept(client, tenant, "Plant")

    assert proposal["draftedBy"] == "person"
    assert proposal["evidence"] is None
    read = await client.get(f"/proposals/{proposal['id']}", headers=tenant.builder.headers)
    body = assert_answer("get", "/v1/proposals/{proposalId}", read)
    assert (body["draftedBy"], body["evidence"]) == ("person", None)


# proves: US-022/C1
async def test_a_grammar_draft_is_recorded_without_its_sentence_and_proposed_as_the_persons(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    result = await parse(client, tenant, TYPED)

    sources = [d["draftSource"] for d in result["drafts"]]
    assert sources and all(s["sentence"] == TYPED for s in sources)
    records = await rows(
        "SELECT * FROM ontaix.parse_draft WHERE id = ANY(:ids)",
        ids=[uuid.UUID(s["ref"]) for s in sources],
    )
    assert len(records) == len(sources)
    assert {r["drafted_by"] for r in records} == {"person"}
    assert all(len(r["sentence_hmac"]) == 32 for r in records)
    assert all(TYPED not in str(value) for r in records for value in r.values())

    created = await batch(client, tenant, result["drafts"])

    proposals = assert_answer("post", "/v1/proposals/batch", created)
    assert {p["draftedBy"] for p in proposals} == {"person"}
    assert {p["evidence"]["sentence"] for p in proposals} == {TYPED}
    assert {p["evidence"]["kind"] for p in proposals} == {"sentence"}
    used = await rows(
        "SELECT proposal_id FROM ontaix.parse_draft WHERE id = ANY(:ids) AND used_at IS NOT NULL",
        ids=[uuid.UUID(s["ref"]) for s in sources],
    )
    assert {str(r["proposal_id"]) for r in used} == {p["id"] for p in proposals}


# proves: US-022/C1
# proves: US-022/C6 NFR-PRV-05 [part]
async def test_a_model_draft_stays_a_model_draft_when_edited_before_it_is_sent(
    client: httpx.AsyncClient, tenant: TenantFixture, fake_llm: FakeLlmClient
) -> None:
    company_id, _ = await add_company(tenant, "Insight")
    await configure(tenant)
    fake_llm.answer(recorded("insight_sells_services"))
    result = await parse(client, tenant, FIRST, company_id)
    assert result["extractor"] == "llm"
    drafts = copy.deepcopy(result["drafts"])
    concept = next(d for d in drafts if d["type"] == "concept")
    concept["label"] = f"{concept['label']} edited"

    created = await batch(client, tenant, drafts)

    assert created.status_code == 202, created.text
    assert {p["draftedBy"] for p in created.json()} == {"model"}
    assert {p["evidence"]["sentence"] for p in created.json()} == {FIRST}


# proves: NFR-SEC-04
# proves: US-022/C6 [part]
async def test_a_forged_ref_is_refused_and_creates_nothing(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    result = await parse(client, tenant, TYPED)
    drafts = copy.deepcopy(result["drafts"])
    drafts[0]["draftSource"]["ref"] = str(uuid.uuid4())
    before = await proposal_count(tenant)

    refused = await batch(client, tenant, drafts)

    assert refused.status_code == 422 and refused.json()["code"] == "draft_ref_invalid"
    assert await proposal_count(tenant) == before


# proves: NFR-SEC-04
# proves: US-022/C6 [part]
async def test_a_changed_sentence_is_refused(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    result = await parse(client, tenant, TYPED)
    drafts = copy.deepcopy(result["drafts"])
    drafts[0]["draftSource"]["sentence"] = "Something nobody said."

    refused = await batch(client, tenant, drafts)

    assert refused.status_code == 422 and refused.json()["code"] == "draft_sentence_mismatch"


# proves: US-022/C6 [part]
async def test_an_expired_ref_is_refused_and_not_taken_as_a_model_draft(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    result = await parse(client, tenant, TYPED)
    refs = [uuid.UUID(d["draftSource"]["ref"]) for d in result["drafts"]]
    await execute(
        "UPDATE ontaix.parse_draft SET created_at = now() - interval '8 days',"
        " expires_at = now() - interval '1 day' WHERE id = ANY(:ids)",
        ids=refs,
    )
    before = await proposal_count(tenant)

    refused = await batch(client, tenant, result["drafts"])

    assert refused.status_code == 422 and refused.json()["code"] == "draft_ref_expired"
    assert await proposal_count(tenant) == before


# proves: NFR-SEC-04
# proves: US-022/C6 [part]
async def test_the_ref_of_another_person_is_refused(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    result = await parse(client, tenant, TYPED, persona=tenant.owner)

    refused = await batch(client, tenant, result["drafts"], tenant.builder)

    assert refused.status_code == 422 and refused.json()["code"] == "draft_ref_invalid"


# proves: NFR-SEC-04
# proves: US-022/C6 [part]
async def test_the_ref_of_another_ontology_is_refused(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    result = await parse(client, tenant, "A plant runs lines.")
    other_id, other_root = await add_company(tenant, "Other")
    drafts = copy.deepcopy(result["drafts"])
    for draft in drafts:
        draft["companyId"] = str(other_id)
        if draft.get("parentId"):
            draft["parentId"] = str(other_root)

    refused = await batch(client, tenant, drafts)

    assert refused.status_code == 422 and refused.json()["code"] == "draft_ref_invalid"


# proves: US-022/C6 [part]
async def test_a_ref_makes_one_proposal_only(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    result = await parse(client, tenant, "A customer places orders.")
    first = await batch(client, tenant, result["drafts"])
    assert first.status_code == 202, first.text
    concept = next(d for d in result["drafts"] if d["type"] == "concept")
    concept["label"] = "Buyer"

    again = await batch(client, tenant, [concept])

    assert again.status_code == 409 and again.json()["code"] == "draft_ref_used"


# proves: US-022/C6 [part]
async def test_a_draft_sent_without_its_source_is_the_callers_own(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    result = await parse(client, tenant, TYPED)
    drafts = [{k: v for k, v in d.items() if k != "draftSource"} for d in result["drafts"]]

    created = await batch(client, tenant, drafts)

    assert created.status_code == 202, created.text
    assert {(p["draftedBy"], p["evidence"] is None) for p in created.json()} == {("person", True)}


# proves: US-022/C6 [part]
async def test_drafts_are_recorded_while_learning_is_off(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    await execute(
        "UPDATE ontaix.ontology SET learning = false WHERE id = :id", id=tenant.company_id
    )

    result = await parse(client, tenant, TYPED)

    assert result["parseId"] is None
    refs = [uuid.UUID(d["draftSource"]["ref"]) for d in result["drafts"]]
    assert len(await rows("SELECT id FROM ontaix.parse_draft WHERE id = ANY(:ids)", ids=refs)) == (
        len(refs)
    )


# proves: NFR-PRV-04 [part]
async def test_the_retention_purge_deletes_expired_records_only(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    old = await parse(client, tenant, TYPED)
    fresh = await parse(client, tenant, "A plant runs lines.")
    old_refs = [uuid.UUID(d["draftSource"]["ref"]) for d in old["drafts"]]
    fresh_refs = [uuid.UUID(d["draftSource"]["ref"]) for d in fresh["drafts"]]
    await execute(
        "UPDATE ontaix.parse_draft SET created_at = now() - interval '8 days',"
        " expires_at = now() - interval '1 day' WHERE id = ANY(:ids)",
        ids=old_refs,
    )

    deleted = await draft_source_service.purge_expired()

    assert deleted >= len(old_refs)
    left = await rows(
        "SELECT id FROM ontaix.parse_draft WHERE id = ANY(:ids)", ids=old_refs + fresh_refs
    )
    assert {r["id"] for r in left} == set(fresh_refs)


# proves: US-022/C2
async def test_a_builder_who_is_not_an_owner_cannot_decide_and_is_told_who_can(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    proposal = await propose_concept(client, tenant, "Line")

    as_builder = assert_answer(
        "get",
        "/v1/proposals/{proposalId}",
        await client.get(f"/proposals/{proposal['id']}", headers=tenant.builder.headers),
    )
    as_governor = await client.get(f"/proposals/{proposal['id']}", headers=tenant.governor.headers)

    assert as_builder["decision"] == {
        "canDecide": False,
        "reason": "not_approver",
        "approvers": [
            {
                "kind": "domain_product_owners",
                "domainProductId": proposal["domainProductId"],
                "domainProductName": "Production",
            },
            {"kind": "governors"},
        ],
    }
    assert as_governor.json()["decision"]["canDecide"] is True
    assert as_governor.json()["decision"]["reason"] is None


# proves: US-022/C2
async def test_only_a_governor_decides_a_new_domain(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    created = await client.post(
        "/domains", json={"name": "Treasury", "color": "#7c3aed"}, headers=tenant.builder.headers
    )
    assert created.status_code == 202, created.text

    read = await client.get(f"/proposals/{created.json()['id']}", headers=tenant.builder.headers)

    assert read.json()["decision"] == {
        "canDecide": False,
        "reason": "governor_needed",
        "approvers": [{"kind": "governors"}],
    }


# proves: US-022/C2
async def test_can_decide_is_true_exactly_when_approve_is_accepted(
    client: httpx.AsyncClient, tenant: TenantFixture, session
) -> None:
    sales_owner = Persona(
        subject=(
            await scoped_user(
                session,
                tenant,
                RoleName.OWNER,
                ScopeKind.DOMAIN,
                domain_key="sales",
            )
        )["X-Ontaix-User"],
        user_id=uuid.uuid4(),
    )
    callers = [tenant.builder, tenant.owner, tenant.governor, sales_owner]
    for index, caller in enumerate(callers):
        for kind in ("concept", "domain"):
            if kind == "concept":
                proposal = await propose_concept(client, tenant, f"Cell {index}")
            else:
                created = await client.post(
                    "/domains",
                    json={"name": f"Area {index}", "color": "#7c3aed"},
                    headers=tenant.builder.headers,
                )
                proposal = created.json()
            read = await client.get(f"/proposals/{proposal['id']}", headers=caller.headers)
            # A proposal the caller cannot read is one it cannot decide.
            can_decide = read.status_code == 200 and read.json()["decision"]["canDecide"]

            approved = await client.post(
                f"/proposals/{proposal['id']}/approve", headers=caller.headers
            )

            assert (approved.status_code == 200) is can_decide, (caller.subject, kind)


# proves: US-022/C2
# proves: FR-MOD-02 [part]
async def test_the_first_approver_of_two_waits_for_another_and_bulk_runs_skip_it(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept = await propose_concept(client, tenant, "Press")
    approved = await client.post(
        f"/proposals/{concept['id']}/approve", headers=tenant.governor.headers
    )
    assert approved.status_code == 200, approved.text
    await configure(tenant, two_approvers=True)
    rename = await client.post(
        "/proposals",
        json={
            "type": "change",
            "changeKind": "rename",
            "payload": {"conceptId": concept["conceptId"], "newLabel": "Stamping press"},
        },
        headers=tenant.builder.headers,
    )
    assert rename.status_code == 202, rename.text
    half = await client.post(
        f"/proposals/{rename.json()['id']}/approve", headers=tenant.governor.headers
    )
    assert half.json()["proposal"]["state"] == "half_approved"

    first = await client.get(f"/proposals/{rename.json()['id']}", headers=tenant.governor.headers)
    second = await client.get(
        f"/proposals/{rename.json()['id']}", headers=tenant.second_governor.headers
    )
    assert first.json()["decision"]["reason"] == "four_eyes"
    assert first.json()["decision"]["canDecide"] is False
    assert second.json()["decision"]["canDecide"] is True

    rejected = await client.post("/proposals/reject-all", headers=tenant.governor.headers)

    assert rejected.status_code == 200, rejected.text
    assert rejected.json()["rejected"] == 0 and rejected.json()["remaining"] == 1
    still = await client.get(f"/proposals/{rename.json()['id']}", headers=tenant.governor.headers)
    assert still.json()["state"] == "half_approved"


# proves: US-020/C4
# proves: FR-MOD-06 [part]
async def test_a_property_is_declared_with_a_name_and_a_type_only(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept = await propose_concept(client, tenant, "Machine")
    await client.post(f"/proposals/{concept['id']}/approve", headers=tenant.governor.headers)
    draft = {"type": "attr", "conceptId": concept["conceptId"], "name": "serial"}

    created = await client.post(
        "/proposals", json={**draft, "attributeType": "text"}, headers=tenant.builder.headers
    )
    refused = await client.post(
        "/proposals", json={**draft, "attributeType": "ref"}, headers=tenant.builder.headers
    )

    assert created.status_code == 202, created.text
    assert created.json()["draftedBy"] == "person"
    decided = await client.post(
        f"/proposals/{created.json()['id']}/approve", headers=tenant.governor.headers
    )
    assert decided.status_code == 200, decided.text
    [attribute] = decided.json()["artefacts"]["attributes"]
    assert (attribute["name"], attribute["type"], attribute["state"]) == (
        "serial",
        "text",
        "approved",
    )
    assert (attribute["value"], attribute["col"], attribute["fill"]) == (None, None, None)
    assert refused.status_code == 422


# proves: US-020/C4
async def test_the_database_refuses_a_declared_reference_property(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept = await propose_concept(client, tenant, "Tool")
    insert = (
        "INSERT INTO ontaix.attribute (tenant_id, concept_id, name, type, state)"
        " VALUES (:t, :c, :name, :type, 'proposed')"
    )

    await execute(insert, t=tenant.tenant_id, c=concept["conceptId"], name="code", type="id")
    with pytest.raises(Exception, match="attribute_read_taught_or_declared"):
        await execute(insert, t=tenant.tenant_id, c=concept["conceptId"], name="link", type="ref")


# proves: US-022/C1
# proves: FR-MOD-06 FR-MOD-02 [part]
async def test_the_evidence_of_a_concept_lists_its_proposals_with_the_callers_rights(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    result = await parse(client, tenant, TYPED)
    created = await batch(client, tenant, result["drafts"])
    concept_proposal = next(p for p in created.json() if p["type"] == "concept")
    concept_id = concept_proposal["conceptId"]
    v2 = "http://test/api/v2"

    listed = await client.get(
        f"{v2}/concepts/{concept_id}/evidence", headers=tenant.governor.headers
    )
    hidden = await client.get(
        f"{v2}/concepts/{concept_id}/evidence", headers=tenant.outsider.headers
    )

    body = assert_answer("get", "/v2/concepts/{conceptId}/evidence", listed)
    assert body["total"] == 1
    [item] = body["items"]
    assert item["proposalId"] == concept_proposal["id"]
    assert (item["draftedBy"], item["state"]) == ("person", "pending")
    assert item["evidence"] == {"kind": "sentence", "sentence": TYPED}
    assert hidden.status_code in (403, 404)


async def owners_concept(client: httpx.AsyncClient, tenant: TenantFixture, label: str) -> dict:
    """A concept the Owner proposes: the Owner may also approve it."""
    response = await client.post(
        "/concepts",
        json={
            "type": "concept",
            "companyId": str(tenant.company_id),
            "parentId": str(tenant.root_id),
            "label": label,
            "domainKey": "production",
            "action": "operates",
        },
        headers=tenant.owner.headers,
    )
    assert response.status_code == 202, response.text
    return response.json()


# proves: US-022/C3
# proves: FR-MOD-04 [part]
async def test_under_four_eyes_the_proposer_gives_no_approval_of_their_own_proposal(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    await configure(tenant, two_approvers=True)
    proposal = await owners_concept(client, tenant, "Kiln")

    read = await client.get(f"/proposals/{proposal['id']}", headers=tenant.owner.headers)
    own = await client.post(f"/proposals/{proposal['id']}/approve", headers=tenant.owner.headers)
    other = await client.post(
        f"/proposals/{proposal['id']}/approve", headers=tenant.governor.headers
    )

    assert read.json()["decision"]["canDecide"] is False
    assert read.json()["decision"]["reason"] == "four_eyes"
    assert own.status_code == 409 and own.json()["code"] == "own_proposal"
    assert other.status_code == 200, other.text


# proves: US-022/C3 US-022/C4
# proves: FR-MOD-04 [part]
async def test_without_four_eyes_the_proposer_approves_their_own_proposal(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    proposal = await owners_concept(client, tenant, "Furnace")

    read = await client.get(f"/proposals/{proposal['id']}", headers=tenant.owner.headers)
    own = await client.post(f"/proposals/{proposal['id']}/approve", headers=tenant.owner.headers)

    assert read.json()["decision"] == {
        "canDecide": True,
        "reason": None,
        "approvers": read.json()["decision"]["approvers"],
    }
    assert own.status_code == 200, own.text


# proves: US-022/C3
# proves: FR-MOD-04 [part]
async def test_under_four_eyes_a_change_needs_two_approvers_other_than_its_proposer(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    concept = await owners_concept(client, tenant, "Dryer")
    assert (
        await client.post(f"/proposals/{concept['id']}/approve", headers=tenant.governor.headers)
    ).status_code == 200
    await configure(tenant, two_approvers=True)
    rename = await client.post(
        "/proposals",
        json={
            "type": "change",
            "changeKind": "rename",
            "payload": {"conceptId": concept["conceptId"], "newLabel": "Drying oven"},
        },
        headers=tenant.owner.headers,
    )
    assert rename.status_code == 202, rename.text
    rename_id = rename.json()["id"]

    own = await client.post(f"/proposals/{rename_id}/approve", headers=tenant.owner.headers)
    first = await client.post(f"/proposals/{rename_id}/approve", headers=tenant.governor.headers)
    own_second = await client.post(
        f"/proposals/{rename_id}/second-approve", headers=tenant.owner.headers
    )
    second = await client.post(
        f"/proposals/{rename_id}/second-approve", headers=tenant.second_governor.headers
    )

    assert own.status_code == 409 and own.json()["code"] == "own_proposal"
    assert first.json()["proposal"]["state"] == "half_approved"
    assert own_second.status_code == 409 and own_second.json()["code"] == "own_proposal"
    assert second.status_code == 200, second.text
    assert second.json()["proposal"]["state"] == "approved"


# proves: US-022/C2
# proves: FR-MOD-04 [part]
async def test_can_decide_matches_approve_for_the_proposer_under_four_eyes(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    for two_approvers in (True, False):
        await configure(tenant, two_approvers=two_approvers)
        proposal = await owners_concept(client, tenant, f"Mill {two_approvers}")
        read = await client.get(f"/proposals/{proposal['id']}", headers=tenant.owner.headers)

        approved = await client.post(
            f"/proposals/{proposal['id']}/approve", headers=tenant.owner.headers
        )

        assert (approved.status_code == 200) is read.json()["decision"]["canDecide"]


async def test_proposal_events_carry_the_drafter_but_no_decision_and_no_evidence(
    client: httpx.AsyncClient, tenant: TenantFixture, session
) -> None:
    result = await parse(client, tenant, TYPED)
    created = await batch(client, tenant, result["drafts"])
    assert created.status_code == 202, created.text
    await client.post(
        f"/proposals/{created.json()[0]['id']}/approve", headers=tenant.governor.headers
    )

    events = await rows(
        "SELECT payload FROM ontaix.outbox WHERE tenant_id = :t AND aggregate = 'proposal'",
        t=tenant.tenant_id,
    )

    proposals = [e["payload"]["proposal"] for e in events if "proposal" in e["payload"]]
    assert proposals
    assert all(p["draftedBy"] == "person" for p in proposals)
    assert all("decision" not in p and "evidence" not in p for p in proposals)
