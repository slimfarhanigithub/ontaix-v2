"""Workspaces and their ontologies (US-025): the first workspace of an organization, its
ontologies, New ontology in place of "Add a company", and top-level concepts (D-104)."""

from __future__ import annotations

import uuid
from collections.abc import Callable

import httpx
import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.storage.tenant_settings import TenantSettings
from tests.auth_helpers import (
    create_member,
    create_organization,
    group_ids,
    ready_member,
    signed_in,
)
from tests.conftest import AccountFixture, Browser, TenantFixture
from tests.contract_answers import assert_answer

pytestmark = pytest.mark.asyncio(loop_scope="session")

V2 = "http://test/api/v2"
EMPTY = {"kind": "empty"}


CREATE_ONTOLOGY = "/v2/workspaces/{workspaceId}/ontologies"


def body(name: str) -> dict[str, object]:
    """New ontology's body: the name, an empty start and the first domain product."""
    return {"name": name, "start": EMPTY, "firstDomainProduct": {"name": f"{name} work"}}


async def new_ontology(
    client: httpx.AsyncClient, tenant: TenantFixture, name: str, **extra: object
) -> httpx.Response:
    created = await client.post(
        f"{V2}/workspaces/{tenant.workspace_id}/ontologies",
        json={**body(name), **extra},
        headers={**tenant.admin.headers, "Idempotency-Key": uuid.uuid4().hex},
    )
    assert_answer("post", CREATE_ONTOLOGY, created)
    return created


async def ontologies_of(
    client: httpx.AsyncClient, tenant: TenantFixture, headers: dict[str, str]
) -> list[dict]:
    listed = await client.get(
        f"{V2}/ontologies",
        params={"filter[workspaceId]": str(tenant.workspace_id)},
        headers=headers,
    )
    assert listed.status_code == 200, listed.text
    return assert_answer("get", "/v2/ontologies", listed)["items"]


# proves: US-025/C5
# proves: US-001/C7 [part]
async def test_an_organization_created_by_the_operator_receives_its_first_workspace(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    """US-025: in wave 0 an organization the operator creates has its first workspace at once,
    named after it, with no ontology in it."""
    operator = await signed_in(browsers(), super_admin)
    name = f"Org {uuid.uuid4().hex[:8]}"
    organization = await create_organization(operator, name)
    groups = await group_ids(operator, organization["id"], "Administrators")
    member, _ = await ready_member(
        browsers(), await create_member(operator, organization["id"], groups)
    )

    workspaces = await member.call("GET", "https://test/api/v2/workspaces")
    assert workspaces.status_code == 200, workspaces.text
    body = assert_answer("get", "/v2/workspaces", workspaces)
    assert [(w["name"], w["status"], w["counts"]) for w in body["items"]] == [
        (name, "active", {"items": 0, "folders": 0})
    ]
    assert body["total"] == 1
    ontologies = await member.call("GET", "https://test/api/v2/ontologies")
    assert ontologies.status_code == 200
    assert assert_answer("get", "/v2/ontologies", ontologies)["items"] == []


# proves: US-025/C4 [part]
async def test_the_workspace_lists_its_ontologies(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    """US-025: Workspaces opens on the workspace, whose page lists its ontologies."""
    workspaces = await client.get(f"{V2}/workspaces", headers=tenant.builder.headers)
    assert workspaces.status_code == 200, workspaces.text
    listed = assert_answer("get", "/v2/workspaces", workspaces)["items"]
    assert [(w["id"], w["counts"]["items"]) for w in listed] == [(str(tenant.workspace_id), 1)]

    (home,) = await ontologies_of(client, tenant, tenant.builder.headers)
    item = home["item"]
    assert (item["id"], item["type"], item["name"], item["description"], item["status"]) == (
        str(tenant.company_id),
        "ontology",
        tenant.company_name,
        "one line of context",
        "draft",
    )
    assert (item["family"], item["workspaceId"]) == ("meaning", str(tenant.workspace_id))
    assert (item["folderId"], item["folderPath"]) == (None, [])
    assert len(home["domainProducts"]) == 9
    assert home["counts"] == {"concepts": 0, "relationships": 0}

    elsewhere = await client.get(
        f"{V2}/ontologies",
        params={"filter[workspaceId]": str(uuid.uuid4())},
        headers=tenant.builder.headers,
    )
    assert elsewhere.status_code == 200
    assert assert_answer("get", "/v2/ontologies", elsewhere)["items"] == []
    outsider = await client.get(f"{V2}/workspaces", headers=tenant.outsider.headers)
    assert outsider.status_code == 403
    assert_answer("get", "/v2/workspaces", outsider)


# proves: US-025/C4 [part]
# proves: FR-MOD-13
async def test_new_ontology_starts_empty_with_its_name_and_description(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    """US-025: New ontology takes a name and what it describes, and starts with no concept and
    no proposal: the starter vocabulary of v1 is not carried (D-105)."""
    created = await new_ontology(
        client, tenant, "Field service", description="repairs at the client"
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["discoveryRunId"] is None
    item = body["ontology"]["item"]
    assert (item["name"], item["description"], item["status"]) == (
        "Field service",
        "repairs at the client",
        "draft",
    )
    assert body["ontology"]["counts"] == {"concepts": 0, "relationships": 0}

    listed = await ontologies_of(client, tenant, tenant.builder.headers)
    assert [o["item"]["name"] for o in listed] == [tenant.company_name, "Field service"]
    scene = (await client.get("/scene", headers=tenant.governor.headers)).json()
    company = next(c for c in scene["companies"] if c["id"] == item["id"])
    assert company["sub"] == "repairs at the client" and company["isHome"] is False
    assert [p["name"] for p in company["domainProducts"]] == ["Field service work"]
    assert [n for n in scene["nodes"] if n["companyId"] == item["id"]] == []
    proposals = (await client.get("/proposals", headers=tenant.governor.headers)).json()
    assert proposals["total"] == 0


# proves: US-025/C4 [part]
async def test_new_ontology_is_refused_to_a_builder_twice_and_outside_the_workspace(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    """US-025: creating an ontology keeps the rules of adding a company in v1."""
    builder = await client.post(
        f"{V2}/workspaces/{tenant.workspace_id}/ontologies",
        json=body("Not mine"),
        headers={**tenant.builder.headers, "Idempotency-Key": uuid.uuid4().hex},
    )
    assert builder.status_code == 403
    assert_answer("post", CREATE_ONTOLOGY, builder)
    assert (await new_ontology(client, tenant, "Twice")).status_code == 201
    again = await new_ontology(client, tenant, "Twice")
    assert again.status_code == 409 and again.json()["code"] == "duplicate_label"
    assert [e["field"] for e in assert_answer("post", CREATE_ONTOLOGY, again)["errors"]] == ["name"]
    elsewhere = await client.post(
        f"{V2}/workspaces/{uuid.uuid4()}/ontologies",
        json=body("Nowhere"),
        headers={**tenant.admin.headers, "Idempotency-Key": uuid.uuid4().hex},
    )
    assert elsewhere.status_code == 404
    assert_answer("post", CREATE_ONTOLOGY, elsewhere)
    from_datasets = await new_ontology(
        client, tenant, "From data", start={"kind": "dataset", "datasetIds": [str(uuid.uuid4())]}
    )
    assert from_datasets.status_code == 422


# proves: US-025/C4 [part]
async def test_an_ontology_is_read_by_its_id_and_the_v1_read_is_deprecated(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    """US-025: `GET /v2/ontologies/{id}` replaces `GET /v1/companies/{id}`, which still answers
    with the Deprecation and Sunset headers."""
    one = await client.get(f"{V2}/ontologies/{tenant.company_id}", headers=tenant.builder.headers)
    assert one.status_code == 200, one.text
    assert assert_answer("get", "/v2/ontologies/{ontologyId}", one)["item"]["name"] == (
        tenant.company_name
    )
    missing = await client.get(f"{V2}/ontologies/{uuid.uuid4()}", headers=tenant.builder.headers)
    assert missing.status_code == 404
    assert_answer("get", "/v2/ontologies/{ontologyId}", missing)
    old = await client.get(f"/companies/{tenant.company_id}", headers=tenant.builder.headers)
    assert old.status_code == 200
    assert (old.headers["Deprecation"], old.headers["Sunset"]) == (
        "@1801699200",
        "Tue, 31 Aug 2027 00:00:00 GMT",
    )
    listed = await client.get("/companies", headers=tenant.builder.headers)
    assert listed.headers["Deprecation"] == "@1801699200"


# proves: US-025/C4 [part]
async def test_the_v1_path_creates_an_ontology_in_the_first_workspace(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    """US-025: `POST /v1/companies` still answers the Studio, in the first workspace; its root
    is the ontology's root handle, and the starter vocabulary is refused (D-105)."""
    created = await client.post(
        "/companies",
        json={"name": "Through v1", "sub": "old path", "start": "one_cell"},
        headers=tenant.admin.headers,
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert body["root"]["id"] == body["company"]["id"] == body["company"]["rootId"]
    assert body["root"]["kind"] == "root" and body["proposals"] == []
    listed = await ontologies_of(client, tenant, tenant.admin.headers)
    assert "Through v1" in [o["item"]["name"] for o in listed]

    starter = await client.post(
        "/companies",
        json={"name": "With starters", "start": "starter_vocabulary"},
        headers=tenant.admin.headers,
    )
    assert starter.status_code == 422


# proves: US-025/C6 [part]
# proves: FR-MOD-13
async def test_a_concept_taught_at_the_top_is_born_with_no_parent(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    """US-025 (D-104): a concept with no parent is created directly in its domain product, with
    no birth relation; a concept taught from it is born from it, as in v1."""
    top = await client.post(
        "/concepts",
        json={
            "type": "concept",
            "companyId": str(tenant.company_id),
            "parentId": str(tenant.root_id),
            "label": "Plant",
            "domainKey": "production",
            "action": "operates",
        },
        headers=tenant.builder.headers,
    )
    assert top.status_code == 202, top.text
    proposal = top.json()
    concept = proposal["artefacts"]["concepts"][0]
    assert (concept["parentId"], concept["birthRelationId"], concept["domainKey"]) == (
        None,
        None,
        "production",
    )
    assert proposal["artefacts"]["relations"] == [] and proposal["relationId"] is None
    decided = await client.post(
        f"/proposals/{proposal['id']}/approve", headers=tenant.governor.headers
    )
    assert decided.status_code == 200, decided.text

    child = await client.post(
        "/concepts",
        json={
            "type": "concept",
            "companyId": str(tenant.company_id),
            "parentLabel": "Plant",
            "label": "Machine",
            "domainKey": "production",
            "action": "has",
        },
        headers=tenant.builder.headers,
    )
    assert child.status_code == 202, child.text
    born = child.json()["artefacts"]["concepts"][0]
    assert born["parentId"] == concept["id"]
    assert born["birthRelationId"] == child.json()["artefacts"]["relations"][0]["id"]

    spec = await client.post(
        "/concepts",
        json={
            "type": "spec",
            "companyId": str(tenant.company_id),
            "parentId": str(tenant.root_id),
            "label": "Kind of ontology",
            "domainKey": "production",
        },
        headers=tenant.builder.headers,
    )
    assert spec.status_code == 409 and spec.json()["code"] == "root_concept"


# proves: US-025/C3 [part]
async def test_the_upgrade_report_of_an_organization_not_from_v1_is_empty(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    """US-025: only an Administrator reads the upgrade report; a new organization has none."""
    report = await client.get(f"{V2}/upgrade-report", headers=tenant.admin.headers)
    assert report.status_code == 200, report.text
    assert assert_answer("get", "/v2/upgrade-report", report) == {
        "items": [],
        "page": 1,
        "pageSize": 40,
        "total": 0,
    }
    refused = await client.get(f"{V2}/upgrade-report", headers=tenant.governor.headers)
    assert refused.status_code == 403
    assert_answer("get", "/v2/upgrade-report", refused)


# proves: US-025/C4 [part]
async def test_creating_an_ontology_checks_the_right_before_the_setting(
    client: httpx.AsyncClient, tenant: TenantFixture, session: AsyncSession
) -> None:
    """A caller without the right to create an ontology is refused for that, and learns
    nothing of the organization's `companyCreation` setting or of the workspace; an
    Administrator is refused for the setting."""
    url = f"{V2}/workspaces/{tenant.workspace_id}/ontologies"
    settings = await session.get(TenantSettings, tenant.tenant_id)
    assert settings is not None
    settings.company_creation = False
    await session.commit()
    try:
        builder = await client.post(
            url,
            json=body("Not mine"),
            headers={**tenant.builder.headers, "Idempotency-Key": uuid.uuid4().hex},
        )
        nowhere = await client.post(
            f"{V2}/workspaces/{uuid.uuid4()}/ontologies",
            json=body("Not mine"),
            headers={**tenant.builder.headers, "Idempotency-Key": uuid.uuid4().hex},
        )
        admin = await client.post(
            url,
            json=body("Off"),
            headers={**tenant.admin.headers, "Idempotency-Key": uuid.uuid4().hex},
        )
    finally:
        settings.company_creation = True
        await session.commit()

    assert builder.status_code == 403, builder.text
    assert assert_answer("post", CREATE_ONTOLOGY, builder)["code"] == "forbidden"
    assert nowhere.status_code == 403, nowhere.text
    assert assert_answer("post", CREATE_ONTOLOGY, nowhere)["code"] == "forbidden"
    assert admin.status_code == 409, admin.text
    assert assert_answer("post", CREATE_ONTOLOGY, admin)["code"] == "company_creation_disabled"


# proves: US-025/C4 [part]
async def test_creating_an_ontology_takes_an_idempotency_key_and_replays_its_answer(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    """NFR-REL-03: the same key and body create one ontology and answer the first answer
    again; the same key with another body is refused; no key is refused."""
    url = f"{V2}/workspaces/{tenant.workspace_id}/ontologies"
    key = {**tenant.admin.headers, "Idempotency-Key": uuid.uuid4().hex}
    first = await client.post(url, json=body("Once"), headers=key)
    again = await client.post(url, json=body("Once"), headers=key)
    other = await client.post(url, json=body("Twice"), headers=key)
    keyless = await client.post(url, json=body("Keyless"), headers=tenant.admin.headers)

    assert first.status_code == 201, first.text
    assert (again.status_code, again.json()) == (201, first.json())
    assert other.status_code == 422 and other.json()["code"] == "idempotency_key_reused"
    assert keyless.status_code == 422
    names = [o["item"]["name"] for o in await ontologies_of(client, tenant, tenant.admin.headers)]
    assert names.count("Once") == 1 and "Twice" not in names and "Keyless" not in names


# proves: US-001/C1 [part]
async def test_a_governor_opens_the_workspace_reads_the_ontology_and_approves_there(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    """In wave 0 a Governor opens Workspaces: the Governor lists the workspace, reads its
    ontology and approves a proposal on it through the v1 path."""
    workspaces = await client.get(f"{V2}/workspaces", headers=tenant.governor.headers)
    assert workspaces.status_code == 200, workspaces.text
    assert [w["id"] for w in workspaces.json()["items"]] == [str(tenant.workspace_id)]
    listed = await ontologies_of(client, tenant, tenant.governor.headers)
    assert [o["item"]["id"] for o in listed] == [str(tenant.company_id)]
    one = await client.get(f"{V2}/ontologies/{tenant.company_id}", headers=tenant.governor.headers)
    assert one.status_code == 200, one.text
    me = await client.get(f"{V2}/me", headers=tenant.governor.headers)
    assert me.status_code == 200, me.text
    assert "workspaces" in me.json()["areas"]

    proposed = await client.post(
        "/concepts",
        json={
            "type": "concept",
            "companyId": str(tenant.company_id),
            "parentId": str(tenant.root_id),
            "label": "Warehouse",
            "domainKey": "production",
            "action": "operates",
        },
        headers=tenant.builder.headers,
    )
    assert proposed.status_code == 202, proposed.text
    approved = await client.post(
        f"/proposals/{proposed.json()['id']}/approve", headers=tenant.governor.headers
    )
    assert approved.status_code == 200, approved.text
    assert approved.json()["proposal"]["state"] == "approved"
