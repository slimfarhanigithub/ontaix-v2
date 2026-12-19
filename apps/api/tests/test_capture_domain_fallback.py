"""Capture in an organization whose domains are named by people: a draft that names no domain
goes to the ontology's first domain product in the organization's order, and an "In <domain>,"
prefix names one of the organization's own domains, by name or key, or is no prefix at all."""

# proves: US-010/C1 [part, file]

from __future__ import annotations

import json

import httpx
import pytest
import pytest_asyncio
from sqlalchemy import text

from app.clients import db_client
from app.services import document_extraction_runner_service, ontology_service
from app.services.ontology_view_service import load_view
from app.utilities.teach_parser import domain_prefix
from tests.conftest import TenantFixture, make_tenant
from tests.llm_fakes import FakeLlmClient
from tests.test_imports import upload as upload_sentences
from tests.test_ontology_import import upload as upload_ontology

pytestmark = pytest.mark.asyncio(loop_scope="session")

PEOPLE_NAMED = ("Assets", "Field service")


@pytest_asyncio.fixture(loop_scope="session")
async def named(migrated_database: str) -> TenantFixture:
    """An organization holding only the domains "Assets" and "Field service", in that order."""
    return await make_tenant(PEOPLE_NAMED)


async def parse(
    client: httpx.AsyncClient, tenant: TenantFixture, text: str, company_id: str | None = None
) -> dict:
    response = await client.post(
        "/teach/parse",
        json={"companyId": company_id or str(tenant.company_id), "text": text},
        headers=tenant.builder.headers,
    )
    assert response.status_code == 200, response.text
    return response.json()


async def batch(client: httpx.AsyncClient, tenant: TenantFixture, drafts: list) -> httpx.Response:
    return await client.post(
        "/proposals/batch", json={"drafts": drafts}, headers=tenant.builder.headers
    )


def concept_domains(drafts: list[dict]) -> set[str]:
    return {d["domainKey"] for d in drafts if d["type"] in ("concept", "spec")}


def test_the_prefix_names_a_domain_of_the_organization_by_name_or_key() -> None:
    domains = [("assets", "Assets"), ("field_service", "Field service")]

    assert domain_prefix("In field service, a technician visits a site", domains) == (
        "field_service",
        "a technician visits a site",
    )
    assert domain_prefix("IN FIELD_SERVICE: a van carries parts", domains)[0] == "field_service"
    assert domain_prefix("In Assets a pump is a machine", domains)[0] == "assets"
    assert domain_prefix("In logistics, a truck carries a pallet", domains) == (
        None,
        "In logistics, a truck carries a pallet",
    )
    assert domain_prefix("In assetsmanagement, a pump is a machine", domains)[0] is None


async def test_a_typed_sentence_drafts_into_the_first_domain_product_and_is_proposed(
    client: httpx.AsyncClient, named: TenantFixture
) -> None:
    result = await parse(client, named, "A pump is a machine")

    assert result["drafts"], result
    assert concept_domains(result["drafts"]) == {"assets"}
    created = await batch(client, named, result["drafts"])
    assert created.status_code == 202, created.text


async def test_a_prefix_naming_a_domain_of_the_organization_drafts_into_it(
    client: httpx.AsyncClient, named: TenantFixture
) -> None:
    result = await parse(client, named, "In field service, a technician repairs pumps")

    assert result["domainKey"] == "field_service"
    assert concept_domains(result["drafts"]) == {"field_service"}
    created = await batch(client, named, result["drafts"])
    assert created.status_code == 202, created.text


async def test_a_prefix_naming_no_domain_of_the_organization_drafts_into_the_fallback(
    client: httpx.AsyncClient, named: TenantFixture
) -> None:
    result = await parse(client, named, "In logistics, a truck carries pallets")

    assert result["domainKey"] is None
    assert result["drafts"], result
    assert concept_domains(result["drafts"]) == {"assets"}
    created = await batch(client, named, result["drafts"])
    assert created.status_code == 202, created.text


async def test_the_fallback_is_the_ontology_s_own_first_domain_product(
    client: httpx.AsyncClient, named: TenantFixture
) -> None:
    """An ontology holding only "Field service" drafts there, though "Assets" comes first in the
    organization."""
    async with db_client.get_platform_session_factory()() as s:
        view = await load_view(s, named.tenant_id)
        company = await ontology_service.add_ontology(
            s,
            view,
            named.workspace_id,
            "Service desk",
            "one line of context",
            is_home=False,
            domain_keys=["field_service"],
        )
        await s.commit()

    result = await parse(client, named, "A van carries parts", str(company.id))

    assert result["drafts"], result
    assert concept_domains(result["drafts"]) == {"field_service"}


async def test_expansion_of_the_root_drafts_into_the_first_domain_product(
    client: httpx.AsyncClient, named: TenantFixture, fake_llm: FakeLlmClient
) -> None:
    def suggestion(key: str, label: str) -> dict:
        return {
            "key": key,
            "parent": "e0",
            "label": label,
            "action": "runs",
            "confidence": 0.9,
            "rationale": f"{label} belongs here.",
        }

    fake_llm.answer(
        json.dumps(
            {
                "suggestions": [
                    suggestion("s1", "Pump station"),
                    {**suggestion("s2", "Service visit"), "domainKey": "field_service"},
                ],
                "links": [],
            }
        )
    )

    expanded = await client.post(
        f"/concepts/{named.root_id}/expand", json={}, headers=named.builder.headers
    )

    assert expanded.status_code == 200, expanded.text
    body = expanded.json()
    assert [(d["label"], d["domainKey"]) for d in body["drafts"]] == [
        ("Pump station", "assets"),
        ("Service visit", "field_service"),
    ]
    assert fake_llm.context()["domainTemplates"] == [
        {"key": "assets", "name": "Assets"},
        {"key": "field_service", "name": "Field service"},
    ]
    proposed = await client.post(
        f"/expansions/{body['expansionId']}/proposals",
        json={"indexes": [0, 1]},
        headers=named.builder.headers,
    )
    assert proposed.status_code == 202, proposed.text


async def test_a_document_extraction_drafts_into_the_first_domain_product(
    client: httpx.AsyncClient, named: TenantFixture, fake_llm: FakeLlmClient
) -> None:
    await _no_waiting_extraction_jobs()
    document = "Our company runs a pump station.\nThe pump station includes a control room.\n"
    uploaded = await upload_sentences(
        client, named.builder, "pumps.txt", document.encode(), "text/plain"
    )
    assert uploaded.status_code == 200, uploaded.text
    started = await client.post(
        f"/import/{uploaded.json()['importId']}/extraction",
        json={"companyId": str(named.company_id)},
        headers=named.builder.headers,
    )
    assert started.status_code == 202, started.text
    job_id = started.json()["id"]

    def node(key: str, parent: dict, label: str, action: str, sentence: int) -> dict:
        return {
            "key": key,
            "parent": parent,
            "label": label,
            "action": action,
            "role": "process",
            "confidence": 0.9,
            "sentenceIndex": sentence,
            "span": label.lower(),
        }

    outline = {
        "pass": "outline",
        "nodes": [
            node("k1", {"handle": "c0"}, "Pump station", "runs", 0),
            node("k2", {"key": "k1"}, "Control room", "includes", 1),
        ],
    }
    fake_llm.answer(
        json.dumps(outline), json.dumps({"pass": "section", "intents": [], "unresolved": []})
    )
    assert await document_extraction_runner_service.run_once() is True

    result = await client.get(f"/extractions/{job_id}/result", headers=named.builder.headers)
    assert result.status_code == 200, result.text
    drafts = result.json()["drafts"]
    assert [(d["label"], d["domainKey"]) for d in drafts] == [
        ("Pump station", "assets"),
        ("Control room", "assets"),
    ]
    proposed = await client.post(
        f"/extractions/{job_id}/proposals",
        json={"indexes": list(range(len(drafts)))},
        headers=named.builder.headers,
    )
    assert proposed.status_code == 202, proposed.text


async def test_an_ontology_import_drafts_into_the_first_domain_product(
    client: httpx.AsyncClient, named: TenantFixture
) -> None:
    uploaded = await upload_ontology(client, named, "plant.ttl")

    assert uploaded.status_code == 200, uploaded.text
    result = uploaded.json()
    assert result["drafts"], result
    assert concept_domains(result["drafts"]) == {"assets"}
    created = await client.post(
        f"/ontology-imports/{result['ontologyImportId']}/proposals",
        json={"indexes": list(range(len(result["drafts"])))},
        headers=named.builder.headers,
    )
    assert created.status_code == 202, created.text


async def _no_waiting_extraction_jobs() -> None:
    """The runner claims the oldest waiting job of any organization, so none is left waiting."""
    async with db_client.get_platform_session_factory()() as s:
        await s.execute(
            text(
                "UPDATE ontaix.document_extraction_job SET state = 'cancelled', phase = NULL,"
                " finished_at = now(), lease_owner = NULL, lease_until = NULL"
                " WHERE state IN ('queued', 'running')"
            )
        )
        await s.commit()
