"""`GET /v2/me`: the signed-in person, the roles of their groups in the organization their session
acts in, with their scopes, and the areas of the rail those roles open."""

from __future__ import annotations

from collections.abc import Callable
from functools import cache
from typing import Any

import httpx
import jsonschema
import pytest
import yaml
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.storage.base import RoleName, ScopeKind
from tests.auth_helpers import (
    create_member,
    create_organization,
    group_ids,
    ready_member,
    signed_in,
)
from tests.conftest import TEST_ORIGIN, AccountFixture, Browser, TenantFixture, make_tenant
from tests.scoped_users import scoped_user
from tests.test_contracts import CONTRACTS
from tests.test_memberships import add_existing, choose
from tests.test_organization_access import entered

ME = "http://test/api/v2/me"
BROWSER_ME = f"{TEST_ORIGIN}/api/v2/me"
EVERY_AREA_WITH_A_PAGE = ["workspaces", "catalog", "monitor", "governance", "admin_portal"]


async def me(client: httpx.AsyncClient, headers: dict[str, str]) -> dict[str, Any]:
    return conforming(await client.get(ME, headers=headers))


async def browser_me(browser: Browser) -> dict[str, Any]:
    return conforming(await browser.call("GET", BROWSER_ME))


def conforming(response: httpx.Response) -> dict[str, Any]:
    """The body of a 200 answer, once it is checked against the contract's `Me` schema."""
    assert response.status_code == 200, response.text
    body = response.json()
    jsonschema.Draft202012Validator(_me_schema()).validate(body)
    return body


@cache
def _me_schema() -> dict[str, Any]:
    spec = yaml.safe_load((CONTRACTS / "openapi.yaml").read_text(encoding="utf-8"))
    return {"$ref": "#/components/schemas/Me", "components": spec["components"]}


# proves: US-001/C1 [part]
@pytest.mark.parametrize(
    ("role", "areas"),
    [
        (RoleName.BUILDER, ["workspaces", "catalog", "monitor"]),
        (RoleName.GOVERNOR, ["workspaces", "catalog", "monitor", "governance"]),
        (RoleName.AUDITOR, ["governance"]),
        (RoleName.ADMINISTRATOR, ["workspaces", "catalog", "monitor", "admin_portal"]),
    ],
)
async def test_an_organization_role_lists_its_scope_and_opens_its_areas(
    client: httpx.AsyncClient,
    session: AsyncSession,
    tenant: TenantFixture,
    role: RoleName,
    areas: list[str],
) -> None:
    headers = await scoped_user(session, tenant, role, ScopeKind.TENANT)

    body = await me(client, headers)

    assert body["organization"] == {"id": str(tenant.tenant_id), "name": f"Tenant {tenant.slug}"}
    assert body["user"]["email"] == headers["X-Ontaix-User"]
    assert body["user"]["status"] == "active"
    assert [g["name"] for g in body["user"]["groups"]] == [body["roles"][0]["group"]["name"]]
    assert len(body["roles"]) == 1
    assigned = body["roles"][0]
    assert assigned["role"] == role.value
    assert assigned["scope"] == {
        "kind": "organization",
        "id": None,
        "name": f"Tenant {tenant.slug}",
    }
    assert assigned["grantedBy"] is None
    assert assigned["grantedAt"]
    assert body["areas"] == areas


# proves: US-001/C1 [part]
async def test_an_owner_of_a_company_holds_owner_on_its_ontology(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    body = await me(client, tenant.owner.headers)

    assert [(r["role"], r["scope"]) for r in body["roles"]] == [
        (
            "owner",
            {"kind": "ontology", "id": str(tenant.company_id), "name": tenant.company_name},
        )
    ]
    assert body["areas"] == ["workspaces", "catalog", "monitor", "governance"]


# proves: US-001/C1 [part]
async def test_an_owner_of_a_domain_holds_owner_on_its_domain_products(
    client: httpx.AsyncClient, session: AsyncSession, tenant: TenantFixture
) -> None:
    headers = await scoped_user(
        session, tenant, RoleName.OWNER, ScopeKind.DOMAIN, domain_key="production"
    )

    body = await me(client, headers)

    [assigned] = body["roles"]
    assert assigned["role"] == "owner"
    assert assigned["scope"]["kind"] == "domain_product"
    assert assigned["scope"]["id"] is None
    assert assigned["scope"]["name"]
    assert body["areas"] == ["workspaces", "catalog", "monitor", "governance"]


# proves: US-001/C1 [part]
async def test_a_member_holds_no_role_and_opens_no_area(
    client: httpx.AsyncClient, session: AsyncSession, tenant: TenantFixture
) -> None:
    headers = await scoped_user(session, tenant, RoleName.MEMBER, ScopeKind.TENANT)

    body = await me(client, headers)

    assert body["roles"] == []
    assert body["areas"] == []
    assert len(body["user"]["groups"]) == 1


async def test_a_person_without_any_group_opens_no_area(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    body = await me(client, tenant.outsider.headers)

    assert body["user"]["groups"] == []
    assert body["roles"] == []
    assert body["areas"] == []


# proves: US-001/C1 [part]
async def test_several_groups_list_every_role_and_open_the_union(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    org = await create_organization(admin)
    groups = await group_ids(admin, org["id"], "Auditors", "Builders")
    member = await create_member(admin, org["id"], groups)
    browser, _ = await ready_member(browsers(), member)

    body = await browser_me(browser)

    assert [(r["group"]["name"], r["role"]) for r in body["roles"]] == [
        ("Auditors", "auditor"),
        ("Builders", "builder"),
    ]
    assert body["areas"] == ["workspaces", "catalog", "monitor", "governance"]


# proves: US-001/C1 [part]
async def test_a_super_admin_acting_in_an_organization_opens_the_areas_of_every_role(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    tenant = await make_tenant()
    admin = await signed_in(browsers(), super_admin)
    await entered(admin, tenant.tenant_id)

    body = await browser_me(admin)

    assert body["organization"]["id"] == str(tenant.tenant_id)
    assert body["user"]["email"] == super_admin.email
    # The access gives the roles; he belongs to no group, so no group lists one.
    assert body["user"]["groups"] == []
    assert body["roles"] == []
    assert body["areas"] == EVERY_AREA_WITH_A_PAGE


async def test_a_support_session_has_no_person_in_the_organization(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    tenant = await make_tenant()
    admin = await signed_in(browsers(), super_admin)
    opened = await admin.call(
        "POST",
        f"/admin/organizations/{tenant.tenant_id}/support-session",
        json={"reason": "Look"},
    )
    assert opened.status_code == 200, opened.text

    response = await admin.call("GET", BROWSER_ME)

    assert response.status_code == 403, response.text


# proves: US-007/C2 [part]
async def test_the_roles_of_another_organization_never_appear(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    a, b = await create_organization(admin), await create_organization(admin)
    b_groups = await group_ids(admin, b["id"], "Administrators", "Governors")
    member = await create_member(admin, a["id"], await group_ids(admin, a["id"], "Members"))
    added = await add_existing(admin, b["id"], member.email, b_groups)
    assert added.status_code == 201, added.text
    browser, _ = await ready_member(browsers(), member)

    assert (await choose(browser, a["id"])).status_code == 200
    in_a = await browser.call("GET", BROWSER_ME)

    body = conforming(in_a)
    assert body["organization"] == {"id": a["id"], "name": a["name"]}
    assert body["user"]["id"] == str(member.user_id)
    assert [g["name"] for g in body["user"]["groups"]] == ["Members"]
    assert body["roles"] == []
    assert body["areas"] == []
    for marker in (b["id"], b["name"], added.json()["id"], *b_groups):
        assert marker not in in_a.text

    assert (await choose(browser, b["id"])).status_code == 200
    in_b = await browser_me(browser)
    assert in_b["organization"]["id"] == b["id"]
    assert sorted(r["role"] for r in in_b["roles"]) == ["administrator", "governor"]
    assert {r["scope"]["name"] for r in in_b["roles"]} == {b["name"]}
    assert in_b["areas"] == EVERY_AREA_WITH_A_PAGE
    assert a["id"] not in (await browser.call("GET", BROWSER_ME)).text


async def test_without_a_session_the_answer_is_401(client: httpx.AsyncClient) -> None:
    response = await client.get(ME)

    assert response.status_code == 401
    assert response.json()["code"] == "unauthorized"
