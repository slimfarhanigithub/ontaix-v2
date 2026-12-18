"""New ontology names its first domain product (FR-MOD-16): the ontology is created with that
one domain product, which is also a new domain of the organization. A new organization holds no
domain until its first ontology."""

from __future__ import annotations

import uuid
from collections.abc import Callable

import httpx
import pytest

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

V2 = "https://test/api/v2"
EMPTY = {"kind": "empty"}
CREATE_ONTOLOGY = "/v2/workspaces/{workspaceId}/ontologies"


async def _administrator_of_a_new_organization(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> tuple[Browser, str]:
    operator = await signed_in(browsers(), super_admin)
    organization = await create_organization(operator)
    groups = await group_ids(operator, organization["id"], "Administrators")
    admin, _ = await ready_member(
        browsers(), await create_member(operator, organization["id"], groups)
    )
    workspaces = await admin.call("GET", f"{V2}/workspaces")
    assert workspaces.status_code == 200, workspaces.text
    return admin, workspaces.json()["items"][0]["id"]


async def _create(
    browser: Browser, workspace_id: str, name: str, **extra: object
) -> httpx.Response:
    created = await browser.call(
        "POST",
        f"{V2}/workspaces/{workspace_id}/ontologies",
        json={"name": name, "start": EMPTY, **extra},
        headers={"Idempotency-Key": uuid.uuid4().hex},
    )
    assert_answer("post", CREATE_ONTOLOGY, created)
    return created


# proves: FR-MOD-16 US-001/C7 [part]
async def test_the_first_ontology_brings_the_first_domain_of_the_organization(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin, workspace_id = await _administrator_of_a_new_organization(browsers, super_admin)
    assert (await admin.call("GET", "/domains")).json() == []

    created = await _create(
        admin, workspace_id, "Field service", firstDomainProduct={"name": "Field operations"}
    )

    assert created.status_code == 201, created.text
    (product,) = created.json()["ontology"]["domainProducts"]
    assert (product["key"], product["name"], product["draftVersion"]) == (
        "field_operations",
        "Field operations",
        0,
    )
    domains = (await admin.call("GET", "/domains")).json()
    assert [(d["key"], d["name"], d["template"]) for d in domains] == [
        ("field_operations", "Field operations", False)
    ]


# proves: FR-MOD-16
async def test_each_ontology_holds_only_the_domain_product_it_was_created_with(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin, workspace_id = await _administrator_of_a_new_organization(browsers, super_admin)
    first = await _create(admin, workspace_id, "Plant", firstDomainProduct={"name": "Production"})
    second = await _create(admin, workspace_id, "Shop", firstDomainProduct={"name": "Sales"})

    assert first.status_code == second.status_code == 201, (first.text, second.text)
    listed = (await admin.call("GET", f"{V2}/ontologies")).json()["items"]
    assert {o["item"]["name"]: [p["key"] for p in o["domainProducts"]] for o in listed} == {
        "Plant": ["production"],
        "Shop": ["sales"],
    }
    domains = (await admin.call("GET", "/domains")).json()
    assert [d["key"] for d in domains] == ["production", "sales"]
    assert len({d["color"] for d in domains}) == 2


# proves: FR-MOD-16
async def test_the_first_domain_product_is_required_named_once_and_has_no_owners_yet(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    """Wave 0 takes the name only; a name another domain of the organization holds is
    refused, and nothing is created."""

    async def create(**body: object) -> httpx.Response:
        response = await client.post(
            f"http://test/api/v2/workspaces/{tenant.workspace_id}/ontologies",
            json={"start": EMPTY, **body},
            headers={**tenant.admin.headers, "Idempotency-Key": uuid.uuid4().hex},
        )
        assert_answer("post", CREATE_ONTOLOGY, response)
        return response

    unnamed = await create(name="No domain")
    owners = await create(
        name="Owned",
        firstDomainProduct={"name": "Owned domain", "ownerUserIds": [str(tenant.owner.user_id)]},
    )
    taken = await create(name="Taken", firstDomainProduct={"name": "production"})

    assert unnamed.status_code == 422, unnamed.text
    assert owners.status_code == 422, owners.text
    assert taken.status_code == 409 and taken.json()["code"] == "duplicate_label", taken.text
    assert [e["field"] for e in taken.json()["errors"]] == ["firstDomainProduct.name"]
    listed = await client.get("http://test/api/v2/ontologies", headers=tenant.admin.headers)
    names = {o["item"]["name"] for o in listed.json()["items"]}
    assert names.isdisjoint({"No domain", "Owned", "Taken"})
    domains = (await client.get("/domains", headers=tenant.admin.headers)).json()
    assert "Owned domain" not in {d["name"] for d in domains}


# proves: US-025/C4 [part]
async def test_the_v1_path_needs_a_domain_and_gives_every_domain_of_the_organization(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    """`POST /v1/companies` names no domain: it keeps the v1 rule, a domain product per domain
    of the organization, and is refused while the organization holds no domain."""
    admin, workspace_id = await _administrator_of_a_new_organization(browsers, super_admin)
    v1 = {"name": "Through v1", "sub": "old path", "start": "one_cell"}

    refused = await admin.call("POST", "/companies", json=v1)
    assert refused.status_code == 409 and refused.json()["code"] == "no_domain", refused.text

    await _create(admin, workspace_id, "Plant", firstDomainProduct={"name": "Production"})
    await _create(admin, workspace_id, "Shop", firstDomainProduct={"name": "Sales"})
    created = await admin.call("POST", "/companies", json=v1)
    assert created.status_code == 201, created.text
    keys = [p["key"] for p in created.json()["company"]["domainProducts"]]
    assert keys == ["production", "sales"]
