"""Adding, renaming, recolouring and deleting a domain product: each is an open proposal that
changes nothing until a person approves it, and changes exactly what it proposed once approved."""

from __future__ import annotations

import httpx
import pytest

from tests.conftest import Persona, TenantFixture
from tests.test_proposals import approved

pytestmark = pytest.mark.asyncio(loop_scope="session")


# proves: US-020/C6
async def test_each_change_of_a_domain_product_waits_as_an_open_proposal_until_approved(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    deal = await approved(client, tenant, "Deal", domain_key="sales")
    home = str(tenant.company_id)

    created = await client.post(
        "/domains",
        json={"name": "Customer care", "color": "#7c3aed"},
        headers=tenant.builder.headers,
    )
    assert created.status_code == 202, created.text
    assert created.json()["state"] == "pending"
    assert created.json()["changeKind"] == "create_domain"
    assert "Customer care" not in {d["name"] for d in await _domains(client, tenant.builder)}
    await _approve(client, tenant.governor, created.json()["id"])
    assert "Customer care" in {d["name"] for d in await _domains(client, tenant.builder)}

    sales = await _domain(client, tenant.builder, "sales")
    renamed = await client.patch(
        "/domains/sales", json={"name": "Commercial"}, headers=tenant.builder.headers
    )
    assert renamed.status_code == 202, renamed.text
    assert renamed.json()["state"] == "pending"
    assert renamed.json()["changeKind"] == "edit_domain"
    assert (await _domain(client, tenant.builder, "sales"))["name"] == "Sales"
    await _approve(client, tenant.governor, renamed.json()["id"])
    after_rename = await _domain(client, tenant.builder, "sales")
    assert (after_rename["name"], after_rename["color"]) == ("Commercial", sales["color"])

    recoloured = await client.patch(
        "/domains/sales", json={"color": "#c2410c"}, headers=tenant.builder.headers
    )
    assert recoloured.status_code == 202, recoloured.text
    assert recoloured.json()["state"] == "pending"
    assert (await _domain(client, tenant.builder, "sales"))["color"] == sales["color"]
    await _approve(client, tenant.governor, recoloured.json()["id"])
    after_colour = await _domain(client, tenant.builder, "sales")
    assert (after_colour["name"], after_colour["color"]) == ("Commercial", "#c2410c")

    products = await client.get(f"/domain-products?companyId={home}", headers=tenant.owner.headers)
    assert products.status_code == 200, products.text
    product = next(p for p in products.json() if p["key"] == "sales")
    deleted = await client.delete(f"/domain-products/{product['id']}", headers=tenant.owner.headers)
    assert deleted.status_code == 202, deleted.text
    assert deleted.json()["state"] == "pending"
    assert deleted.json()["changeKind"] == "delete_domain"
    assert await _members(client, tenant, product["id"]) == 1
    scene = (await client.get("/scene", headers=tenant.builder.headers)).json()
    assert deal["id"] in {n["id"] for n in scene["nodes"]}
    await _approve(client, tenant.owner, deleted.json()["id"])
    assert await _members(client, tenant, product["id"]) == 0
    scene = (await client.get("/scene", headers=tenant.builder.headers)).json()
    assert deal["id"] not in {n["id"] for n in scene["nodes"]}


async def _domains(client: httpx.AsyncClient, persona: Persona) -> list[dict]:
    response = await client.get("/domains", headers=persona.headers)
    assert response.status_code == 200, response.text
    return response.json()


async def _domain(client: httpx.AsyncClient, persona: Persona, key: str) -> dict:
    return next(d for d in await _domains(client, persona) if d["key"] == key)


async def _members(client: httpx.AsyncClient, tenant: TenantFixture, product_id: str) -> int:
    response = await client.get(f"/domain-products/{product_id}", headers=tenant.governor.headers)
    assert response.status_code == 200, response.text
    return response.json()["counts"]["members"]


async def _approve(client: httpx.AsyncClient, persona: Persona, proposal_id: str) -> None:
    decided = await client.post(f"/proposals/{proposal_id}/approve", headers=persona.headers)
    assert decided.status_code == 200, decided.text
    assert decided.json()["proposal"]["state"] == "approved"
