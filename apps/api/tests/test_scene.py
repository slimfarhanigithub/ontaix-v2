"""The scene snapshot and the lineage of a model built through the API (US-025), and tenant
isolation between two organizations (US-007).

The model is the example model of `tests/example_model.py`, proposed by a Builder and approved
by a Governor in the tenant's home ontology, with a second ontology linked by an equivalence
(`tests.test_export.build_model`). Nothing is seeded.
"""

from __future__ import annotations

import httpx
import pytest
import pytest_asyncio

from tests import example_model
from tests.conftest import TenantFixture, make_tenant
from tests.test_export import build_model

pytestmark = pytest.mark.asyncio(loop_scope="session")


@pytest_asyncio.fixture(loop_scope="session")
async def built(client: httpx.AsyncClient, migrated_database: str) -> tuple[TenantFixture, dict]:
    tenant = await make_tenant()
    other = await build_model(client, tenant)
    return tenant, other


# proves: US-025/C1 [part]
async def test_the_scene_holds_both_ontologies_with_their_counts(
    client: httpx.AsyncClient, built: tuple[TenantFixture, dict]
) -> None:
    """US-025: the canvas reads both ontologies, their concepts and their domain products."""
    tenant, other = built
    response = await client.get("/scene", headers=tenant.governor.headers)

    assert response.status_code == 200, response.text
    scene = response.json()
    assert [c["name"] for c in scene["companies"]] == [
        tenant.company_name,
        other["company"]["name"],
    ]
    home, second = scene["companies"]
    assert home["isHome"] is True and second["isHome"] is False
    assert home["rootId"] == home["id"]
    rows = sum(
        1
        for b in example_model.BATCHES
        for r in b.rows
        if not isinstance(r, example_model.RelationRow)
    )
    # The example rows, the reversed birth and the pending concept of `build_model`.
    assert home["counts"]["concepts"] == rows + 2
    assert second["counts"]["concepts"] == 1
    assert home["counts"]["equivalences"] == 1 and second["counts"]["equivalences"] == 1
    assert len(home["domainProducts"]) == 9
    production = next(p for p in home["domainProducts"] if p["key"] == "production")
    assert production["version"] == f"v1.{production['revision']}"
    assert production["revision"] > 0
    assert all(n["kind"] == "concept" for n in scene["nodes"])
    top_level = [n for n in scene["nodes"] if n["parentId"] is None]
    assert top_level and all(n["birthRelationId"] is None for n in top_level)


# proves: US-025/C1 [part]
# proves: FR-MOD-08
async def test_the_lineage_starts_at_the_ontology(
    client: httpx.AsyncClient, built: tuple[TenantFixture, dict]
) -> None:
    """US-025: a concept's ancestors run from its ontology down; a top-level concept has no
    birth sentence, since nothing was divided to make it."""
    tenant, _ = built
    scene = (await client.get("/scene", headers=tenant.governor.headers)).json()
    product = next(n for n in scene["nodes"] if n["label"] == "Product")

    lineage = (
        await client.get(f"/concepts/{product['id']}/lineage", headers=tenant.governor.headers)
    ).json()
    assert [a["label"] for a in lineage["ancestors"]] == [
        tenant.company_name,
        "Plant",
        "Production line",
        "Work order",
    ]
    assert lineage["ancestors"][0]["how"] == "the company"
    assert lineage["ancestors"][1]["how"] == ""
    assert lineage["ancestors"][2]["how"] == "Plant runs Production line"
    assert lineage["caption"].startswith(
        f"{tenant.company_name} → Plant → Production line → Work order → Product"
    )


# proves: US-007/C2 [part]
async def test_tenant_isolation(
    client: httpx.AsyncClient, built: tuple[TenantFixture, dict]
) -> None:
    """US-007: nothing of one organization is read or written from another."""
    tenant, _ = built
    stranger = await make_tenant()
    mine = (await client.get("/scene", headers=tenant.governor.headers)).json()
    theirs = (await client.get("/scene", headers=stranger.governor.headers)).json()

    assert {c["id"] for c in mine["companies"]}.isdisjoint({c["id"] for c in theirs["companies"]})
    assert [c["name"] for c in theirs["companies"]] == [stranger.company_name]

    plant = next(n for n in mine["nodes"] if n["label"] == "Plant")
    headers = stranger.governor.headers
    assert (await client.get(f"/concepts/{plant['id']}", headers=headers)).status_code == 404
    lineage = await client.get(f"/concepts/{plant['id']}/lineage", headers=headers)
    assert lineage.status_code == 404
    company = await client.get(f"/companies/{tenant.company_id}", headers=headers)
    assert company.status_code == 404
    workspace = await client.get(
        "http://test/api/v2/ontologies",
        params={"filter[workspaceId]": str(tenant.workspace_id)},
        headers=headers,
    )
    assert workspace.status_code == 200 and workspace.json()["items"] == []
    intruder = await client.post(
        "/concepts",
        json={
            "type": "concept",
            "companyId": str(tenant.company_id),
            "parentId": plant["id"],
            "label": "Intruder",
            "domainKey": "production",
            "action": "has",
        },
        headers=stranger.builder.headers,
    )
    assert intruder.status_code == 404
    outsider = await client.get("/scene", headers=tenant.outsider.headers)
    assert outsider.status_code == 403
    assert outsider.json()["code"] == "forbidden"
