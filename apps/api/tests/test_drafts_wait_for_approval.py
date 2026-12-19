"""What a model or a file produced waits in Changes for an explicit approval, even when the
person who started it is an Owner who could approve their own proposal; Approve all takes it in
one click.

Three origins, each started by the Owner of the home ontology with four-eyes off: the drafts of a
taught sentence (a recorded model answer), the suggestions of Expand (a recorded model answer)
and the proposals of an imported ontology file.
"""

from __future__ import annotations

import json

import httpx
import pytest

from tests.conftest import TenantFixture
from tests.llm_fakes import FakeLlmClient, recorded
from tests.test_concept_expansion import SALES_ANSWER
from tests.test_ontology_import import upload
from tests.test_proposals import approved
from tests.test_teach_extraction import FIRST, configure

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _taught(client: httpx.AsyncClient, tenant: TenantFixture) -> list[dict]:
    response = await client.post(
        "/teach/parse",
        json={"companyId": str(tenant.company_id), "text": FIRST},
        headers=tenant.owner.headers,
    )
    assert response.status_code == 200, response.text
    result = response.json()
    assert result["extractor"] == "llm"
    assert all(d.get("draftSource") for d in result["drafts"])
    created = await client.post(
        "/proposals/batch", json={"drafts": result["drafts"]}, headers=tenant.owner.headers
    )
    assert created.status_code == 202, created.text
    return created.json()


async def _expanded(client: httpx.AsyncClient, tenant: TenantFixture) -> list[dict]:
    sales = await approved(client, tenant, "Sales", "sales")
    response = await client.post(
        f"/concepts/{sales['id']}/expand", json={"depth": 2}, headers=tenant.owner.headers
    )
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["llmOutcome"] == "used" and body["drafts"]
    created = await client.post(
        f"/expansions/{body['expansionId']}/proposals",
        json={"indexes": list(range(len(body["drafts"])))},
        headers=tenant.owner.headers,
    )
    assert created.status_code == 202, created.text
    return created.json()


async def _imported(client: httpx.AsyncClient, tenant: TenantFixture) -> list[dict]:
    uploaded = await upload(client, tenant, "plant.rdf", persona=tenant.owner)
    assert uploaded.status_code == 200, uploaded.text
    result = uploaded.json()
    created = await client.post(
        f"/ontology-imports/{result['ontologyImportId']}/proposals",
        json={"indexes": list(range(len(result["drafts"])))},
        headers=tenant.owner.headers,
    )
    assert created.status_code == 202, created.text
    return created.json()


async def _approved_labels(client: httpx.AsyncClient, tenant: TenantFixture) -> set[str]:
    response = await client.get("/scene", headers=tenant.owner.headers)
    assert response.status_code == 200, response.text
    return {n["label"] for n in response.json()["nodes"] if not n["pending"]}


# proves: US-022/C5
# proves: FR-MOD-02 [part]
@pytest.mark.parametrize(
    ("origin", "drafted_by"),
    [("taught", "model"), ("expand", "model"), ("ontology_file", "file")],
)
async def test_what_a_model_or_a_file_produced_waits_for_the_owner_who_started_it(
    client: httpx.AsyncClient,
    tenant: TenantFixture,
    fake_llm: FakeLlmClient,
    origin: str,
    drafted_by: str,
) -> None:
    await configure(tenant, two_approvers=False)
    fake_llm.answer(recorded("insight_sells_services") if origin == "taught" else SALES_ANSWER)
    make = {"taught": _taught, "expand": _expanded, "ontology_file": _imported}[origin]
    proposals = await make(client, tenant)

    assert proposals
    assert {p["state"] for p in proposals} == {"pending"}
    assert {p["draftedBy"] for p in proposals} == {drafted_by}
    concepts = {p["title"] for p in proposals if p["type"] in ("concept", "spec")}
    assert concepts
    assert not concepts & await _approved_labels(client, tenant)
    for p in proposals:
        read = await client.get(f"/proposals/{p['id']}", headers=tenant.owner.headers)
        assert read.status_code == 200, read.text
        assert read.json()["state"] == "pending"
        assert read.json()["decision"]["canDecide"] is True
    listed = await client.get("/proposals", headers=tenant.owner.headers)
    assert listed.status_code == 200, listed.text
    open_ids = {p["id"] for p in listed.json()["items"]}
    assert {p["id"] for p in proposals} <= open_ids

    one_click = await client.post("/proposals/approve-all", headers=tenant.owner.headers)

    assert one_click.status_code == 200, one_click.text
    assert one_click.json()["approved"] >= len(proposals)
    for p in proposals:
        read = await client.get(f"/proposals/{p['id']}", headers=tenant.owner.headers)
        assert read.json()["state"] == "approved", json.dumps(read.json())[:400]
    assert concepts <= await _approved_labels(client, tenant)
