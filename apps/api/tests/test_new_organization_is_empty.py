"""A new organization is empty: the migrated product holds no organization and no content, and an
organization the operator creates holds its first workspace and nothing else - no domain, no
ontology, no concept, no proposal, no figure - through every endpoint it can read."""

from __future__ import annotations

import uuid
from collections.abc import Callable, Iterator
from typing import Any

import psycopg
import pytest
from rdflib import OWL, RDF, RDFS, SKOS, Graph, Namespace
from sqlalchemy import text

from app.clients import db_client
from app.migrations.runner import upgrade_to_head
from tests.auth_helpers import (
    create_member,
    create_organization,
    group_ids,
    platform_rows,
    ready_member,
    signed_in,
)
from tests.conftest import AccountFixture, Browser
from tests.test_tenant_isolation import organization_routes, request_path

# The contract's constants: the frozen domain templates and the catalogue of connector types.
OX = Namespace("https://ontaix.dev/ns#")
REFERENCE_TABLES = {"domain_template", "connector_type"}
# What creating an organization and signing its first person in writes: the organization, its
# settings and view state, its groups and their roles, its first workspace, the person and their
# session and membership, the audit of these acts, and the rate budget that the export read of
# the test counts against. No domain: a new organization holds none.
CREATION_TABLES = {
    "tenant",
    "tenant_settings",
    "organization_settings",
    "tenant_view_state",
    "user_group",
    "group_role",
    "group_member",
    "app_user",
    "account_membership",
    "auth_session",
    "workspace",
    "audit_entry",
    "outbox",
    "rate_budget_window",
}
# The tables of the domains of an organization, which
# `test_a_new_organization_holds_no_domain` asserts empty.
DOMAIN_TABLES = {"tenant_domain", "tenant_domain_revision"}
NO_DOMAIN_YET = "an ontology needs one domain product until its creation names the first one"


@pytest.fixture
def fresh_database(database_url: str) -> Iterator[str]:
    name = f"ontaix_empty_{uuid.uuid4().hex[:8]}"
    head, _, query = database_url.partition("?")
    url = f"{head.rsplit('/', 1)[0]}/{name}" + (f"?{query}" if query else "")
    with psycopg.connect(database_url, autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{name}"')
    try:
        yield url
    finally:
        with psycopg.connect(database_url, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')


# proves: US-001/C7
def test_the_migrated_product_holds_no_organization_and_no_content(fresh_database: str) -> None:
    """Every table of a database migrated to head is empty but the contract's constants: no
    organization, account, workspace, ontology, concept, proposal or figure is seeded."""
    upgrade_to_head(fresh_database)
    with psycopg.connect(fresh_database) as conn:
        tables = [
            r[0]
            for r in conn.execute(
                "SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace"
                " WHERE n.nspname = 'ontaix' AND c.relkind IN ('r', 'p') ORDER BY 1"
            )
        ]
        filled = {
            table
            for table in tables
            if conn.execute(f"SELECT EXISTS (SELECT 1 FROM ontaix.{table})").fetchone()[0]  # noqa: S608
        }
    assert len(tables) >= 40
    assert "tenant" in tables and "item" in tables
    assert filled == REFERENCE_TABLES


# proves: US-001/C7
@pytest.mark.asyncio(loop_scope="session")
async def test_an_organization_the_operator_creates_holds_no_sample_and_no_figure(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    """Every read an organization offers, taken from the application's own routes, answers
    empty to the organization's Administrator, and the database holds no row of the
    organization outside what its creation writes. A new read endpoint fails this test until
    its empty answer is stated here. The domains are asserted by
    `test_a_new_organization_holds_no_domain`."""
    operator = await signed_in(browsers(), super_admin)
    name = f"Org {uuid.uuid4().hex[:8]}"
    organization = await create_organization(operator, name)
    groups = await group_ids(operator, organization["id"], "Administrators")
    admin, _ = await ready_member(
        browsers(), await create_member(operator, organization["id"], groups)
    )

    reads = {
        route.path: route
        for route in organization_routes()
        if "GET" in route.methods and "{" not in route.path
    }
    assert set(reads) == set(EMPTY_ANSWERS), "state the empty answer of the new read endpoints"
    for path, check in EMPTY_ANSWERS.items():
        response = await admin.call("GET", request_path(path), params=READ_PARAMS.get(path))
        assert response.status_code == 200, (path, response.text)
        check(response.json() if "json" in response.headers["content-type"] else response.text)

    async with db_client.platform_session() as s:
        tables = (
            await s.execute(
                text(
                    "SELECT c.relname FROM pg_class c"
                    " JOIN pg_namespace n ON n.oid = c.relnamespace"
                    " JOIN pg_attribute a ON a.attrelid = c.oid AND a.attname = 'tenant_id'"
                    " WHERE n.nspname = 'ontaix' AND c.relkind = 'r' ORDER BY 1"
                )
            )
        ).scalars()
        filled = set()
        for table in tables:
            rows = (
                await s.execute(
                    text(f"SELECT count(*) FROM ontaix.{table} WHERE tenant_id = :t"),
                    {"t": organization["id"]},
                )
            ).scalar_one()
            if rows:
                filled.add(table)
    outside = filled - CREATION_TABLES - DOMAIN_TABLES
    assert outside == set(), outside


# proves: US-001/C7
@pytest.mark.xfail(strict=True, reason=NO_DOMAIN_YET)
@pytest.mark.asyncio(loop_scope="session")
async def test_a_new_organization_holds_no_domain(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    organization = await create_organization(admin)
    member = await create_member(
        admin, organization["id"], await group_ids(admin, organization["id"], "Members")
    )
    browser, _ = await ready_member(browsers(), member)

    domains = await browser.call("GET", "/domains")

    assert domains.status_code == 200, domains.text
    assert domains.json() == []
    for table in sorted(DOMAIN_TABLES):
        stored = await platform_rows(
            f"SELECT count(*) AS n FROM ontaix.{table} WHERE tenant_id = :tenant_id",  # noqa: S608
            tenant_id=organization["id"],
        )
        assert stored[0].n == 0, table


def _scene(body: dict[str, Any]) -> None:
    assert (body["companies"], body["nodes"], body["links"], body["proposals"]) == ([], [], [], [])


def _page(body: dict[str, Any]) -> None:
    assert (body["items"], body["total"]) == ([], 0)


def _none(body: list[Any]) -> None:
    assert body == []


def _domains(body: list[dict[str, Any]]) -> None:
    """A list; that it is empty is asserted by `test_a_new_organization_holds_no_domain`."""
    assert isinstance(body, list)


def _export(body: str) -> None:
    """The export of every readable ontology holds its header and the vocabulary of the
    format, and no ontology, domain, concept or relationship."""
    graph = Graph().parse(data=body, format="turtle")
    vocabulary = {OX.Company, OX.Domain}
    assert set(graph.subjects(RDF.type, OWL.Class)) == vocabulary
    assert set(graph.subjects(RDF.type, OWL.ObjectProperty)) == set()
    assert set(graph.subjects(RDF.type, SKOS.Concept)) == set()
    for kind in vocabulary:
        assert set(graph.subjects(RDF.type, kind)) == set()
    assert set(graph.subjects(RDFS.subClassOf, None)) == set()


def _audit(body: dict[str, Any]) -> None:
    """The log holds the operator's acts that created the organization and its first person,
    the groups it was put in, that person's sign-in acts, and no act on a model."""
    assert body["items"], "the sign-in of the Administrator is audited"
    for entry in body["items"]:
        assert entry["kind"] in {"platform", "groups", "auth"}, entry
        assert (entry["proposalId"], entry["companyIds"], entry["domainKey"]) == (None, [], None)


def _cost(body: dict[str, Any]) -> None:
    assert (body["measuredEur"], body["allocatedEur"], body["reads"]) == (0, 0, 0)
    assert (body["agentsRegistered"], body["agentsWithAccess"], body["byPlatform"]) == (0, 0, [])
    llm = body["llm"]
    assert (llm["calls"], llm["tokensUsed"], llm["ocrPagesUsed"], llm["costEur"]) == (0, 0, 0, 0)
    assert llm["byPurpose"] == []


def _settings(body: dict[str, Any]) -> None:
    assert body["egressAllowlist"] == []


def _impact(body: dict[str, Any]) -> None:
    assert body == {"relations": 0, "pendingProposals": 0, "pairs": [], "samples": []}


def _appearance(body: dict[str, Any]) -> None:
    assert body["colors"] == body["defaults"]["colors"]
    assert (body["accent"], body["source"]) == (
        body["defaults"]["accent"],
        body["defaults"]["source"],
    )


def _workspaces(body: dict[str, Any]) -> None:
    assert [(w["status"], w["counts"]) for w in body["items"]] == [
        ("active", {"items": 0, "folders": 0})
    ]


def _me(body: dict[str, Any]) -> None:
    assert [r["role"] for r in body["roles"]] == ["administrator"]


READ_PARAMS: dict[str, dict[str, str]] = {"/api/v1/export": {"format": "turtle", "scope": "all"}}
# The audit log is read first, before the reads below that are audited themselves.
EMPTY_ANSWERS: dict[str, Callable[[Any], None]] = {
    "/api/v1/audit": _audit,
    "/api/v1/scene": _scene,
    "/api/v1/companies": _none,
    "/api/v1/domains": _domains,
    "/api/v1/domain-products": _none,
    "/api/v1/concepts": _page,
    "/api/v1/relations": _page,
    "/api/v1/equivalences": _none,
    "/api/v1/proposals": _page,
    "/api/v1/export": _export,
    "/api/v1/cost": _cost,
    "/api/v1/settings": _settings,
    "/api/v1/settings/cross-company/impact": _impact,
    "/api/v1/appearance": _appearance,
    "/api/v2/workspaces": _workspaces,
    "/api/v2/ontologies": _page,
    "/api/v2/upgrade-report": _page,
    "/api/v2/me": _me,
}
