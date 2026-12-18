"""Two organizations, A and B: a signed-in member of A never sees, reads or changes B's data,
through any endpoint the API serves, and row-level security holds under the repositories.

The endpoint sweeps enumerate the application's own routes, so an endpoint added later is
covered without editing this file. The database tests run as the application role itself.
"""

from __future__ import annotations

import ast
import re
import uuid
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
import pytest
import pytest_asyncio
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError, ProgrammingError

from app.clients import db_client
from app.clients.llm_client import set_llm_client
from app.main import API_PREFIX, API_V2_PREFIX, app
from tests.auth_helpers import create_member, group_ids, ready_member, signed_in
from tests.conftest import TEST_ORIGIN, AccountFixture, Browser, TenantFixture, make_tenant
from tests.llm_fakes import FakeLlmClient
from tests.test_concept_expansion import SALES_ANSWER as EXPANSION_ANSWER
from tests.test_domains import created_domain
from tests.test_imports import upload as upload_document
from tests.test_ontology_import import upload as upload_ontology
from tests.test_proposals import approved
from tests.test_usage_learning import batch, decide, parse

EXCLUDED_PREFIXES = (f"{API_PREFIX}/auth", f"{API_PREFIX}/admin", f"{API_PREFIX}/healthz")
APP_ROOT = Path(__file__).resolve().parents[1] / "app"
# Modules that may use the platform role: sign-in, the platform portal, the admin CLI,
# cross-organization purges, the extraction runner's claim, and the dev header lookup.
PLATFORM_ROLE_MODULES = {
    "app/auth.py",
    "app/clients/db_client.py",
    "app/services/auth_upkeep_service.py",
    "app/services/concept_expansion_service.py",
    "app/services/document_extraction_runner_service.py",
    "app/services/document_extraction_service.py",
    "app/services/draft_source_service.py",
    "app/services/import_purge_service.py",
    "app/services/learning_service.py",
    "app/services/llm_usage_service.py",
    "app/services/rate_limit_service.py",
    "app/services/teach_session_service.py",
}
PLATFORM_NAMES = {"platform_session", "get_platform_session_factory", "platform_session_dependency"}
# The usage-learning tables, every one of them scoped by tenant_id like the others.
LEARNING_TABLES = ("teach_parse", "proposal_learning_source", "learning_example", "company_alias")
# The tenant domain tables, scoped by tenant_id like the others.
DOMAIN_TABLES = ("tenant_domain", "tenant_domain_revision")
# Sign-in tables that carry a tenant_id: the application role holds no privilege on them.
SIGN_IN_TABLES = ("account_membership", "auth_session")


@dataclass(frozen=True)
class OrganizationB:
    tenant: TenantFixture
    proposal_id: str
    concept_id: str
    domain_product_id: str
    markers: tuple[str, ...]


@pytest_asyncio.fixture(loop_scope="session")
async def member_a(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> tuple[Browser, TenantFixture]:
    """A signed-in member of organization A holding Administrator, Governor and Builder."""
    a = await make_tenant()
    admin = await signed_in(browsers(), super_admin)
    groups = await group_ids(
        admin, str(a.tenant_id), "admin group", "governor group", "builder group"
    )
    member = await create_member(admin, a.tenant_id, groups)
    browser, _ = await ready_member(browsers(), member)
    return browser, a


@pytest_asyncio.fixture(loop_scope="session")
async def organization_b(client: httpx.AsyncClient) -> OrganizationB:
    """Organization B with a company, its root and a pending proposal of a new concept."""
    b = await make_tenant()
    proposed = await client.post(
        "/concepts",
        json={
            "type": "concept",
            "companyId": str(b.company_id),
            "parentId": str(b.root_id),
            "label": "Secret Formula",
            "domainKey": "production",
            "action": "operates",
        },
        headers=b.builder.headers,
    )
    assert proposed.status_code == 202, proposed.text
    products = await client.get("/domain-products", headers=b.governor.headers)
    return OrganizationB(
        tenant=b,
        proposal_id=proposed.json()["id"],
        concept_id=str(b.root_id),
        domain_product_id=products.json()[0]["id"],
        markers=(
            str(b.tenant_id),
            str(b.company_id),
            str(b.root_id),
            proposed.json()["id"],
            b.company_name,
            "Secret Formula",
            b.slug,
        ),
    )


@dataclass(frozen=True)
class Route:
    path: str
    methods: set[str]


def organization_routes() -> list[Route]:
    """Every organization endpoint the application serves, from its own OpenAPI document."""
    paths = app.openapi()["paths"]
    return [
        Route(path=path, methods={m.upper() for m in operations})
        for path, operations in paths.items()
        if path.startswith((f"{API_PREFIX}/", f"{API_V2_PREFIX}/"))
        and not path.startswith(EXCLUDED_PREFIXES)
    ]


def request_path(path: str) -> str:
    """A served path as a test browser requests it: relative to its `/api/v1` base, absolute for
    the other versions."""
    if path.startswith(f"{API_PREFIX}/"):
        return path[len(API_PREFIX) :]
    return f"{TEST_ORIGIN}{path}"


def b_path(route: Route, b: OrganizationB) -> str:
    ids = {
        "company_id": str(b.tenant.company_id),
        "concept_id": b.concept_id,
        "proposal_id": b.proposal_id,
        "domain_product_id": b.domain_product_id,
    }
    path = request_path(route.path)
    return re.sub(r"\{(\w+)\}", lambda m: ids.get(m.group(1), str(uuid.uuid4())), path)


def b_bodies(b: OrganizationB) -> list[dict[str, Any]]:
    company, root = str(b.tenant.company_id), b.concept_id
    return [
        {},
        {
            "type": "concept",
            "companyId": company,
            "parentId": root,
            "label": "Leak",
            "domainKey": "production",
            "action": "leaks",
        },
        {"type": "relation", "aId": root, "bId": root, "action": "leaks"},
        {"aId": root, "bId": root},
        {"companyId": company, "text": "Secret Formula has leak"},
        {"companyId": company},
        {"name": "Leak Co", "sub": "leak", "start": "one_cell"},
        {"label": "Leaked"},
        {"hidden": True},
        {"indexes": [0]},
    ]


async def b_snapshot(b: OrganizationB) -> dict[str, Any]:
    """Every row count of B, read on the platform role, to compare before and after."""
    tables = await _tenant_tables()
    async with db_client.platform_session() as s:
        counts = {
            t: (
                await s.execute(
                    text(f"SELECT count(*) FROM ontaix.{t} WHERE tenant_id = :t"),
                    {"t": b.tenant.tenant_id},
                )
            ).scalar_one()
            for t in tables
        }
        counts["proposal_state"] = (
            await s.execute(
                text("SELECT state::text FROM ontaix.proposal WHERE id = :p"), {"p": b.proposal_id}
            )
        ).scalar_one()
        counts["company_name"] = (
            await s.execute(
                text("SELECT name FROM ontaix.item WHERE id = :c"), {"c": b.tenant.company_id}
            )
        ).scalar_one()
    return counts


# proves: US-007/C2
# proves: NFR-SEC-01 [part]
async def test_every_list_and_read_of_a_shows_nothing_of_b(
    member_a: tuple[Browser, TenantFixture], organization_b: OrganizationB
) -> None:
    browser, a = member_a
    swept = 0
    for route in organization_routes():
        if "GET" not in route.methods or "{" in route.path:
            continue
        response = await browser.call("GET", request_path(route.path))
        swept += 1
        assert response.status_code < 500, (route.path, response.text)
        for marker in organization_b.markers:
            assert marker not in response.text, (route.path, marker)
    assert swept >= 8
    scene = (await browser.call("GET", "/scene")).json()
    assert [c["id"] for c in scene["companies"]] == [str(a.company_id)]


# proves: US-007/C2
# proves: NFR-SEC-01 [part]
async def test_every_read_by_id_of_b_is_not_found(
    member_a: tuple[Browser, TenantFixture], organization_b: OrganizationB
) -> None:
    browser, _ = member_a
    swept = 0
    for route in organization_routes():
        if "GET" not in route.methods or "{" not in route.path:
            continue
        response = await browser.call("GET", b_path(route, organization_b))
        swept += 1
        assert response.status_code in (403, 404, 410), (route.path, response.status_code)
        for marker in organization_b.markers[4:]:
            assert marker not in response.text, (route.path, marker)
    assert swept >= 6


# proves: US-007/C2
# proves: NFR-SEC-01 [part]
async def test_no_write_of_a_changes_b(
    member_a: tuple[Browser, TenantFixture], organization_b: OrganizationB
) -> None:
    browser, _ = member_a
    before = await b_snapshot(organization_b)
    swept = 0
    for route in organization_routes():
        for method in route.methods - {"GET", "HEAD"}:
            for body in b_bodies(organization_b):
                response = await browser.call(method, b_path(route, organization_b), json=body)
                swept += 1
                # 503 is the speech token's answer when no Speech resource is configured.
                assert response.status_code < 500 or response.status_code == 503, (
                    method,
                    route.path,
                    response.text,
                )
                if "{" in route.path:
                    assert response.status_code >= 400, (method, route.path, response.text)
                for marker in organization_b.markers[4:]:
                    assert marker not in response.text, (method, route.path, marker)
    assert swept >= 100
    assert await b_snapshot(organization_b) == before


async def test_the_dev_header_of_a_reads_nothing_of_b(
    client: httpx.AsyncClient, tenant: TenantFixture, organization_b: OrganizationB
) -> None:
    for path in ("/scene", "/companies", "/proposals", "/concepts", "/audit"):
        response = await client.get(path, headers=tenant.admin.headers)
        for marker in organization_b.markers:
            assert marker not in response.text, (path, marker)
    response = await client.get(
        f"/proposals/{organization_b.proposal_id}", headers=tenant.admin.headers
    )
    assert response.status_code == 404


# proves: US-007/C2
# proves: NFR-SEC-01 [part]
async def test_row_level_security_fails_closed_without_an_organization(
    organization_b: OrganizationB,
) -> None:
    tables = await _tenant_tables()
    async with db_client.get_session_factory()() as s:
        for table in [*tables, "tenant"]:
            count = (await s.execute(text(f"SELECT count(*) FROM ontaix.{table}"))).scalar_one()
            assert count == 0, table


# proves: US-007/C2
# proves: NFR-SEC-01 [part]
async def test_row_level_security_confines_the_application_role_to_one_organization(
    tenant: TenantFixture, organization_b: OrganizationB
) -> None:
    b = organization_b.tenant
    tables = await _tenant_tables()
    async with db_client.tenant_session(tenant.tenant_id) as s:
        for table in tables:
            foreign = (
                await s.execute(
                    text(f"SELECT count(*) FROM ontaix.{table} WHERE tenant_id <> :a"),
                    {"a": tenant.tenant_id},
                )
            ).scalar_one()
            assert foreign == 0, table
        tenants = (await s.execute(text("SELECT id FROM ontaix.tenant"))).scalars().all()
        assert tenants == [tenant.tenant_id]
        changed = await s.execute(
            text("UPDATE ontaix.item SET name = 'Hijacked' WHERE tenant_id = :b"),
            {"b": b.tenant_id},
        )
        assert changed.rowcount == 0
        await s.rollback()
    with pytest.raises(DBAPIError, match="row-level security"):
        async with db_client.tenant_session(tenant.tenant_id) as s:
            await s.execute(
                text("INSERT INTO ontaix.user_group (tenant_id, name) VALUES (:b, 'Intruders')"),
                {"b": b.tenant_id},
            )


@pytest.mark.parametrize(
    "statement",
    [
        "SELECT count(*) FROM ontaix.account",
        "SELECT count(*) FROM ontaix.account_membership",
        "SELECT count(*) FROM ontaix.auth_session",
        "SELECT count(*) FROM ontaix.password_credential",
        "SELECT count(*) FROM ontaix.sign_in_throttle",
        "SELECT count(*) FROM ontaix.platform_audit_entry",
        "UPDATE ontaix.organization_settings SET company_mode = 'multiple'",
        "UPDATE ontaix.tenant SET disabled_at = NULL",
    ],
)
async def test_the_application_role_cannot_touch_sign_in_or_platform_tables(
    tenant: TenantFixture, statement: str
) -> None:
    with pytest.raises(ProgrammingError, match="permission denied"):
        async with db_client.tenant_session(tenant.tenant_id) as s:
            await s.execute(text(statement))


async def test_the_learning_of_b_is_invisible_to_a(
    client: httpx.AsyncClient, tenant: TenantFixture, organization_b: OrganizationB
) -> None:
    """B's usage learning - its parse records, proposal sources, lessons and aliases - is read
    by nobody in A: neither through A's organization session nor through A's API."""
    b = organization_b.tenant
    taught = await parse(client, b, b.owner, "A plant has customers")
    for proposal in await batch(client, b.owner, taught):
        await decide(client, b.owner, proposal["id"])
    async with db_client.platform_session() as s:
        await s.execute(
            text(
                "INSERT INTO ontaix.company_alias"
                " (tenant_id, company_id, heard, meant, actor_user_id)"
                " VALUES (:t, :c, 'Custommer', 'Customer', :u)"
            ),
            {"t": b.tenant_id, "c": b.company_id, "u": b.owner.user_id},
        )
        await s.commit()
        for table in LEARNING_TABLES:
            rows = (
                await s.execute(
                    text(f"SELECT count(*) FROM ontaix.{table} WHERE tenant_id = :b"),
                    {"b": b.tenant_id},
                )
            ).scalar_one()
            assert rows >= 1, table
    async with db_client.tenant_session(tenant.tenant_id) as s:
        for table in LEARNING_TABLES:
            seen = (
                await s.execute(
                    text(f"SELECT count(*) FROM ontaix.{table} WHERE tenant_id = :b"),
                    {"b": b.tenant_id},
                )
            ).scalar_one()
            assert seen == 0, table
    read = await client.get(f"/companies/{b.company_id}/learning", headers=tenant.admin.headers)
    assert read.status_code == 404, read.text


async def test_the_domains_of_b_are_invisible_to_a(
    client: httpx.AsyncClient, tenant: TenantFixture, organization_b: OrganizationB
) -> None:
    """B's tenant domains - the templates and a custom one - are read, changed and weighed by
    nobody in A: not through A's API, not through A's organization session."""
    b = organization_b.tenant
    secret = await created_domain(client, b, "Secret Ops")
    listed = await client.get("/domains", headers=tenant.governor.headers)
    assert listed.status_code == 200, listed.text
    assert secret["key"] not in {d["key"] for d in listed.json()}
    assert "Secret Ops" not in {d["name"] for d in listed.json()}
    renamed = await client.patch(
        f"/domains/{secret['key']}", json={"name": "Hijacked"}, headers=tenant.builder.headers
    )
    assert renamed.status_code == 404, renamed.text
    weighed = await client.post(
        "/deletion-impact",
        json={"companyId": str(b.company_id), "wholeCompany": True},
        headers=tenant.governor.headers,
    )
    assert weighed.status_code == 404, weighed.text
    async with db_client.platform_session() as s:
        for table in DOMAIN_TABLES:
            rows = (
                await s.execute(
                    text(f"SELECT count(*) FROM ontaix.{table} WHERE tenant_id = :b"),
                    {"b": b.tenant_id},
                )
            ).scalar_one()
            assert rows >= 10, table
    async with db_client.tenant_session(tenant.tenant_id) as s:
        for table in DOMAIN_TABLES:
            seen = (
                await s.execute(
                    text(f"SELECT count(*) FROM ontaix.{table} WHERE tenant_id = :b"),
                    {"b": b.tenant_id},
                )
            ).scalar_one()
            assert seen == 0, table
        changed = await s.execute(
            text("UPDATE ontaix.tenant_domain SET name = 'Hijacked' WHERE tenant_id = :b"),
            {"b": b.tenant_id},
        )
        assert changed.rowcount == 0
        await s.rollback()


async def test_the_export_of_b_is_not_for_a(
    client: httpx.AsyncClient, tenant: TenantFixture, organization_b: OrganizationB
) -> None:
    """A exports neither B's company nor B's domain product, and A's export of every readable
    company never names B."""
    b = organization_b
    by_company = await client.get(
        "/export",
        params={"format": "owl", "scope": "company", "companyId": str(b.tenant.company_id)},
        headers=tenant.governor.headers,
    )
    assert by_company.status_code == 404, by_company.text
    by_domain = await client.get(
        "/export",
        params={"format": "owl", "scope": "domain", "domainProductId": b.domain_product_id},
        headers=tenant.governor.headers,
    )
    assert by_domain.status_code == 404, by_domain.text
    everything = await client.get(
        "/export", params={"format": "turtle", "scope": "all"}, headers=tenant.governor.headers
    )
    assert everything.status_code == 200, everything.text
    assert not any(marker in everything.text for marker in b.markers)


def test_only_the_listed_modules_use_the_platform_role() -> None:
    """Every other module reaches the database through a session bound to an organization."""
    offenders = []
    for path in APP_ROOT.rglob("*.py"):
        relative = path.relative_to(APP_ROOT.parent).as_posix()
        names = {
            node.id if isinstance(node, ast.Name) else node.attr
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8")))
            if isinstance(node, ast.Name | ast.Attribute)
        }
        if names & PLATFORM_NAMES and relative not in PLATFORM_ROLE_MODULES:
            offenders.append(relative)
    assert offenders == []


def test_no_module_opens_an_unbound_application_session() -> None:
    """An application session is opened only bound to an organization (`tenant_session`) or by
    the request dependency, which the caller dependency binds; `auth.py` resolves the cookie in
    one unbound transaction that reads nothing but `resolve_session()`."""
    offenders = [
        path.relative_to(APP_ROOT.parent).as_posix()
        for path in APP_ROOT.rglob("*.py")
        if "get_session_factory()()" in path.read_text(encoding="utf-8")
        and path.relative_to(APP_ROOT.parent).as_posix()
        not in {"app/auth.py", "app/clients/db_client.py"}
    ]
    assert offenders == []


async def _tenant_tables() -> list[str]:
    """Every organization table: the ones with a tenant_id the application role may touch."""
    async with db_client.platform_session() as s:
        rows = await s.execute(
            text(
                "SELECT c.relname FROM pg_class c"
                " JOIN pg_namespace n ON n.oid = c.relnamespace"
                " JOIN pg_attribute a ON a.attrelid = c.oid AND a.attname = 'tenant_id'"
                " WHERE n.nspname = 'ontaix' AND c.relkind = 'r'"
                " ORDER BY 1"
            )
        )
        return [name for name in rows.scalars() if name not in SIGN_IN_TABLES]


# proves: US-007/C2
# proves: NFR-SEC-01 [part]
async def test_every_table_carries_its_organization_under_row_level_security_or_is_closed(
    migrated_database: str,
) -> None:
    """Every table of the schema, read from the catalog, is one of three kinds: it carries its
    organization in a non-null `tenant_id` under row-level security that confines the
    application role to the organization of the transaction; it is the organization itself,
    confined the same way by its `id`; or the application role cannot change it and reads
    nothing in it that names an organization (reference tables), or holds no privilege on it at
    all (sign-in and platform tables). The application role owns no table
    and cannot bypass row-level security."""
    async with db_client.platform_session() as s:
        bypass = (
            await s.execute(text("SELECT rolbypassrls FROM pg_roles WHERE rolname = 'ontaix_app'"))
        ).scalar_one()
        tables = (
            await s.execute(
                text(
                    "SELECT c.relname, c.relrowsecurity, pg_get_userbyid(c.relowner),"
                    " has_table_privilege('ontaix_app', c.oid, 'SELECT'),"
                    " has_table_privilege('ontaix_app', c.oid, 'INSERT')"
                    " OR has_table_privilege('ontaix_app', c.oid, 'UPDATE')"
                    " OR has_table_privilege('ontaix_app', c.oid, 'DELETE'),"
                    " (SELECT NOT a.attnotnull FROM pg_attribute a WHERE a.attrelid = c.oid"
                    "   AND a.attname = 'tenant_id' AND NOT a.attisdropped),"
                    " EXISTS (SELECT 1 FROM pg_constraint k WHERE k.conrelid = c.oid"
                    "   AND k.contype = 'f' AND k.confrelid = 'ontaix.tenant'::regclass)"
                    " FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace"
                    " WHERE n.nspname = 'ontaix' AND c.relkind IN ('r', 'p') ORDER BY 1"
                )
            )
        ).all()
        policies = {
            (r.tablename, r.policyname): r
            for r in (
                await s.execute(
                    text(
                        "SELECT tablename, policyname, roles::text AS roles, cmd, qual,"
                        " with_check FROM pg_policies WHERE schemaname = 'ontaix'"
                    )
                )
            ).all()
        }
    assert bypass is False
    assert len(tables) >= 40, "the catalog query found too few tables"
    problems = []
    for name, rls, owner, readable, writable, tenant_nullable, names_tenant in tables:
        if owner == "ontaix_app":
            problems.append(f"{name}: owned by the application role")
        if not readable and not writable:
            continue
        if tenant_nullable is not None or name == "tenant":
            column = "id" if name == "tenant" else "tenant_id"
            policy = policies.get((name, "tenant_isolation"))
            if tenant_nullable:
                problems.append(f"{name}: tenant_id may be null")
            if not rls:
                problems.append(f"{name}: no row-level security")
            if policy is None or policy.roles != "{ontaix_app}" or policy.cmd != "ALL":
                problems.append(f"{name}: no tenant_isolation policy for every command")
                continue
            confined = f"({column} = current_tenant_id())"
            if _unqualified(policy.qual) != confined:
                problems.append(f"{name}: reads not confined ({policy.qual})")
            if name != "tenant" and _unqualified(policy.with_check) != confined:
                problems.append(f"{name}: writes not confined ({policy.with_check})")
            others = [p for (t, _), p in policies.items() if t == name and "ontaix_app" in p.roles]
            if len(others) != 1:
                problems.append(f"{name}: another policy opens it to the application role")
        else:
            if writable:
                problems.append(f"{name}: no organization, yet the application role writes it")
            if readable and names_tenant:
                problems.append(f"{name}: names an organization, yet the application reads it")
    assert problems == []


@dataclass(frozen=True)
class ObjectsOfB:
    organization: OrganizationB
    ids: dict[str, str]


@pytest_asyncio.fixture(loop_scope="session")
async def objects_of_b(client: httpx.AsyncClient) -> ObjectsOfB:
    """Organization C, a third one, holding a real object for every kind an endpoint names by
    its identifier: a concept, a relation, a pending proposal, a domain product, a custom domain,
    a lesson, an expansion, an ontology import, a document import and its extraction."""
    c = await make_tenant()
    concept = await approved(client, c, "Hidden Valve")
    neighbour = await approved(client, c, "Hidden Pump")
    related = await client.post(
        "/relations",
        json={"type": "relation", "aId": neighbour["id"], "bId": concept["id"], "action": "hides"},
        headers=c.builder.headers,
    )
    assert related.status_code == 202, related.text
    await decide(client, c.governor, related.json()["id"])
    pending = await client.post(
        "/concepts",
        json={
            "type": "concept",
            "companyId": str(c.company_id),
            "parentId": concept["id"],
            "label": "Hidden Seal",
            "domainKey": "production",
            "action": "seals",
        },
        headers=c.builder.headers,
    )
    assert pending.status_code == 202, pending.text
    domain = await created_domain(client, c, "Hidden Ops")
    taught = await parse(client, c, c.owner, "A plant has customers")
    for proposal in await batch(client, c.owner, taught):
        await decide(client, c.owner, proposal["id"])
    model = FakeLlmClient()
    model.answer(EXPANSION_ANSWER)
    set_llm_client(model)
    try:
        expanded = await client.post(
            f"/concepts/{concept['id']}/expand", json={}, headers=c.builder.headers
        )
    finally:
        set_llm_client(None)
    assert expanded.status_code == 200, expanded.text
    ontology_import = await upload_ontology(client, c, "plant.ttl")
    assert ontology_import.status_code == 200, ontology_import.text
    document = await upload_document(
        client, c.builder, "hidden.txt", b"The paint shop has a spray booth.\n", "text/plain"
    )
    assert document.status_code == 200, document.text
    import_id = document.json()["importId"]
    extraction = await client.post(
        f"/import/{import_id}/extraction",
        json={"companyId": str(c.company_id)},
        headers=c.builder.headers,
    )
    assert extraction.status_code == 202, extraction.text
    extraction_id = extraction.json()["id"]
    cancelled = await client.delete(f"/extractions/{extraction_id}", headers=c.builder.headers)
    assert cancelled.status_code < 300, cancelled.text
    async with db_client.platform_session() as s:
        relation_id = (
            await s.execute(
                text(
                    "SELECT id FROM ontaix.relation"
                    " WHERE tenant_id = :t AND a_id = :a AND b_id = :b"
                ),
                {"t": c.tenant_id, "a": neighbour["id"], "b": concept["id"]},
            )
        ).scalar_one()
        lesson_id = (
            await s.execute(
                text("SELECT id FROM ontaix.learning_example WHERE tenant_id = :t LIMIT 1"),
                {"t": c.tenant_id},
            )
        ).scalar_one()
    products = await client.get("/domain-products", headers=c.governor.headers)
    ids = {
        "company_id": str(c.company_id),
        "ontology_id": str(c.company_id),
        "workspace_id": str(c.workspace_id),
        "concept_id": concept["id"],
        "relation_id": str(relation_id),
        "proposal_id": pending.json()["id"],
        "domain_product_id": products.json()[0]["id"],
        "domain_key": domain["key"],
        "lesson_id": str(lesson_id),
        "expansion_id": expanded.json()["expansionId"],
        "ontology_import_id": ontology_import.json()["ontologyImportId"],
        "import_id": import_id,
        "extraction_id": extraction_id,
    }
    organization = OrganizationB(
        tenant=c,
        proposal_id=ids["proposal_id"],
        concept_id=ids["concept_id"],
        domain_product_id=ids["domain_product_id"],
        markers=(
            c.company_name,
            "Hidden Valve",
            "Hidden Pump",
            "Hidden Seal",
            "Hidden Ops",
            c.slug,
            neighbour["id"],
        ),
    )
    return ObjectsOfB(organization=organization, ids=ids)


# proves: US-007/C2
# proves: NFR-SEC-01 [part]
async def test_every_route_that_names_a_real_object_of_another_organization_refuses_it(
    client: httpx.AsyncClient, member_a: tuple[Browser, TenantFixture], objects_of_b: ObjectsOfB
) -> None:
    """Every organization route with a path parameter is called by a member of A with the
    identifier of a real object of the other organization, never a made-up one: a read answers
    not found or forbidden and shows nothing of it, a write changes nothing. The same read by
    the other organization's own Administrator or Builder finds the object (a result not ready yet
    answers 409), so each identifier is real. A route whose
    parameter names a kind of object this test does not create fails it, so a new endpoint is
    covered as it arrives."""
    browser, _ = member_a
    b, ids = objects_of_b.organization, objects_of_b.ids
    routes = [r for r in organization_routes() if "{" in r.path]
    named = {name for r in routes for name in re.findall(r"\{(\w+)\}", r.path)}
    assert named - ids.keys() == set(), "create an object of B for these parameters"
    before = await b_snapshot(b)
    calls = 0
    for route in routes:
        path = re.sub(r"\{(\w+)\}", lambda m: ids[m.group(1)], request_path(route.path))
        if "GET" in route.methods:
            own = [
                (await client.get(path, headers=persona.headers)).status_code
                for persona in (b.tenant.admin, b.tenant.builder)
            ]
            assert any(code < 300 or code == 409 for code in own), (route.path, own)
        for method in sorted(route.methods - {"HEAD"}):
            for body in [{}] if method == "GET" else b_bodies(b):
                response = await browser.call(method, path, json=body)
                calls += 1
                refusals = (403, 404, 410) if method == "GET" else (400, 403, 404, 409, 410, 422)
                assert response.status_code in refusals, (
                    method,
                    route.path,
                    response.status_code,
                    response.text,
                )
                for marker in (*b.markers, *ids.values()):
                    if marker in path:
                        continue
                    assert marker not in response.text, (method, route.path, marker)
    assert calls >= 100
    assert await b_snapshot(b) == before


def _unqualified(expression: str | None) -> str | None:
    """A policy expression as PostgreSQL prints it, without the schema of its function."""
    return expression.replace("ontaix.", "") if expression else expression
