"""What an ontology holds in wave 0: what v1 held, its domain products, its concepts, their
properties and their relationships, each proposed and approved through the API and read back
from the scene. States, transitions, rules and metrics are not elements of wave 0."""

from __future__ import annotations

import httpx
import pytest

from tests.conftest import TenantFixture
from tests.test_workspaces import new_ontology

pytestmark = pytest.mark.asyncio(loop_scope="session")


async def _approve_all(client: httpx.AsyncClient, tenant: TenantFixture) -> None:
    response = await client.post("/proposals/approve-all", headers=tenant.governor.headers)
    assert response.status_code == 200, response.text


async def _propose(client: httpx.AsyncClient, tenant: TenantFixture, drafts: list[dict]) -> None:
    response = await client.post(
        "/proposals/batch", json={"drafts": drafts}, headers=tenant.builder.headers
    )
    assert response.status_code == 202, response.text


# proves: US-025/C8
# proves: FR-MOD-01 [part]
async def test_an_ontology_holds_domain_products_concepts_properties_and_relationships(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    created = await new_ontology(client, tenant, "Plant floor")
    assert created.status_code == 201, created.text
    ontology = created.json()["ontology"]["item"]["id"]

    domain = await client.post(
        "/domains", json={"name": "Upkeep", "color": "#7c3aed"}, headers=tenant.builder.headers
    )
    assert domain.status_code == 202, domain.text
    await _approve_all(client, tenant)

    await _propose(
        client,
        tenant,
        [
            {
                "type": "concept",
                "companyId": ontology,
                "parentId": ontology,
                "label": "Plant",
                "domainKey": "upkeep",
                "action": "operates",
            },
            {
                "type": "concept",
                "companyId": ontology,
                "parentLabel": "Plant",
                "label": "Machine",
                "domainKey": "upkeep",
                "action": "includes",
            },
            {
                "type": "spec",
                "companyId": ontology,
                "parentLabel": "Machine",
                "label": "Pump",
                "domainKey": "upkeep",
            },
            {
                "type": "concept",
                "companyId": ontology,
                "parentId": ontology,
                "label": "Crew",
                "domainKey": "upkeep",
                "action": "employs",
            },
            {
                "type": "relation",
                "companyId": ontology,
                "aLabel": "Crew",
                "bLabel": "Machine",
                "action": "services",
            },
            {
                "type": "attr",
                "companyId": ontology,
                "conceptLabel": "Machine",
                "name": "rated power",
                "attributeType": "number",
            },
        ],
    )
    await _approve_all(client, tenant)
    scene = (await client.get("/scene", headers=tenant.governor.headers)).json()
    nodes = {n["label"]: n for n in scene["nodes"] if n["companyId"] == ontology}
    home_machine = await client.post(
        "/concepts",
        json={
            "type": "concept",
            "companyId": str(tenant.company_id),
            "parentId": str(tenant.root_id),
            "label": "Equipment",
            "domainKey": "production",
            "action": "has",
        },
        headers=tenant.builder.headers,
    )
    assert home_machine.status_code == 202, home_machine.text
    await _approve_all(client, tenant)
    equipment = home_machine.json()["artefacts"]["concepts"][0]["id"]
    same = await client.post(
        "/equivalences",
        json={"aId": nodes["Machine"]["id"], "bId": equipment},
        headers=tenant.builder.headers,
    )
    assert same.status_code == 202, same.text
    await _approve_all(client, tenant)

    scene = (await client.get("/scene", headers=tenant.governor.headers)).json()
    company = next(c for c in scene["companies"] if c["id"] == ontology)
    assert "Upkeep" in [p["name"] for p in company["domainProducts"]]

    nodes = {n["label"]: n for n in scene["nodes"] if n["companyId"] == ontology}
    assert set(nodes) == {"Plant", "Machine", "Pump", "Crew"}
    assert all(n["state"] == "approved" and n["domainKey"] == "upkeep" for n in nodes.values())
    assert nodes["Machine"]["parentId"] == nodes["Plant"]["id"]
    assert [(a["name"], a["type"]) for a in nodes["Machine"]["attributes"]] == [
        ("rated power", "number")
    ]

    ids = {n["id"]: label for label, n in nodes.items()}
    ids[equipment] = "Equipment"
    links = {
        (ids.get(link["aId"]), link["kind"], link["label"], ids.get(link["bId"]))
        for link in scene["links"]
        if "kind" in link and (link["aId"] in ids or link["bId"] in ids)
    }
    assert all(link["state"] == "approved" for link in scene["links"] if "kind" in link)
    names = {(a, kind, b) for a, kind, _, b in links}
    # A named relationship, "includes", "is a" and "equivalent to", as v1 drew them.
    assert ("Crew", "rel", "Machine") in names
    assert {("Plant", "rel", "Machine"), ("Machine", "rel", "Plant")} & names
    assert {("Pump", "isa", "Machine")} <= names
    assert {("Machine", "same", "Equipment"), ("Equipment", "same", "Machine")} & names
    labels = {label for _, _, label, _ in links}
    assert {"services", "includes"} <= labels


# proves: US-025/C8
async def test_states_transitions_rules_and_metrics_are_no_element_of_an_ontology_in_wave_0(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    for kind in ("state", "transition", "rule", "metric"):
        refused = await client.post(
            "/proposals",
            json={"type": kind, "companyId": str(tenant.company_id), "label": "Running"},
            headers=tenant.builder.headers,
        )
        assert refused.status_code == 422, (kind, refused.text)

    scene = (await client.get("/scene", headers=tenant.governor.headers)).json()
    words = ("state", "transition", "rule", "metric")
    assert not [k for k in scene if any(k.lower().startswith(w) for w in words)]
    for company in scene["companies"]:
        assert not [k for k in company if any(k.lower().startswith(w) for w in words)]
