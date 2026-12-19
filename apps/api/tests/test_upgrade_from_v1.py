"""Upgrade from v1 (US-025, US-007): a real v1 database brought to workspaces.

The v1 database is built by running the v1 migrations (revision 0001 from the earlier schema
contract, then 0002 to 0015) and loading the rows v1's own code wrote
(`fixtures/v1_database/v1_data.sql`, made by `make_v1_data.py`: two organizations, each with a
home company and a second one, company cells, concepts born from them and from each other, a
specialisation, an equivalence across companies, a taught attribute, pending proposals, and
roles on the organization, on one company and on one domain). Everything below is read from the
database before and after `alembic upgrade head`.
"""

from __future__ import annotations

import uuid
from collections.abc import AsyncIterator, Iterator
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import httpx
import psycopg
import pytest
import pytest_asyncio

from app.clients import db_client
from tests.contract_answers import assert_answer
from tests.test_migrations import OLD_SCHEMA, _upgrade, _url_for

# The tests of this file together prove the upgrade of a v1 database: one workspace per
# organization, each company an ontology with its name, description and concepts in their domain
# products, no company cell, and a concept born from it at the top.
# proves: US-025/C3 [file]

V1_DATA = Path(__file__).parent / "fixtures" / "v1_database" / "v1_data.sql"
V1_HEAD = "0015"
NEW_TABLES = {
    "workspace",
    "item",
    "upgrade_report_entry",
    "idempotency_key",
    "parse_draft",
    "support_session_reason",
}
V2 = "http://test/api/v2"
# Rows that describe the company cell itself: they leave with it (D-080).
CELL_TABLES = {"concept", "relation"}


@dataclass(frozen=True)
class Upgraded:
    url: str
    counts_before: dict[str, int]
    companies: list[tuple[Any, ...]]
    tenants: list[tuple[Any, ...]]
    cells: set[uuid.UUID]
    concepts_before: dict[uuid.UUID, tuple[Any, ...]]
    relations_before: dict[uuid.UUID, tuple[uuid.UUID, uuid.UUID]]
    roles_before: list[tuple[Any, ...]]
    attributes_on_cells: int


@pytest.fixture(scope="module")
def upgraded(migrated_database: str) -> Iterator[Upgraded]:
    name = f"ontaix_v1_{uuid.uuid4().hex[:8]}"
    with psycopg.connect(migrated_database, autocommit=True) as admin:
        admin.execute(f'CREATE DATABASE "{name}"')
    url = _url_for(migrated_database, name)
    try:
        monkeypatch = pytest.MonkeyPatch()
        monkeypatch.setenv("ONTAIX_SCHEMA_SQL", str(OLD_SCHEMA))
        _upgrade(url, "0001")
        monkeypatch.delenv("ONTAIX_SCHEMA_SQL")
        _upgrade(url, V1_HEAD)
        with psycopg.connect(url) as conn:
            with conn.cursor() as cursor:
                cursor.execute(V1_DATA.read_text(encoding="utf-8"))
            conn.commit()
        before = _read_v1(url)
        _upgrade(url, "head")
        yield before
    finally:
        with psycopg.connect(migrated_database, autocommit=True) as admin:
            admin.execute(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')


def _read_v1(url: str) -> Upgraded:
    with psycopg.connect(url) as conn:
        conn.execute("SET search_path TO ontaix, public")
        cells = {r[0] for r in conn.execute("SELECT id FROM concept WHERE kind = 'root'")}
        assert len(cells) == 4, "the v1 rows must hold the company cells of four companies"
        return Upgraded(
            url=url,
            counts_before=_counts(conn),
            companies=conn.execute(
                "SELECT id, tenant_id, key, name, sub, position, is_home, learning, language,"
                " created_at FROM company ORDER BY id"
            ).fetchall(),
            tenants=conn.execute("SELECT id, name FROM tenant ORDER BY id").fetchall(),
            cells=cells,
            concepts_before={
                r[0]: r[1:]
                for r in conn.execute(
                    "SELECT id, company_id, domain_product_id, parent_id, birth_relation_id,"
                    " birth_action, label FROM concept WHERE kind = 'concept'"
                )
            },
            relations_before={
                r[0]: (r[1], r[2]) for r in conn.execute("SELECT id, a_id, b_id FROM relation")
            },
            roles_before=conn.execute(
                "SELECT id, tenant_id, group_id, role::text, scope_kind::text, scope_company_id,"
                " scope_domain_key FROM group_role ORDER BY id"
            ).fetchall(),
            attributes_on_cells=conn.execute(
                "SELECT count(*) FROM attribute a JOIN concept c ON c.id = a.concept_id"
                " WHERE c.kind = 'root'"
            ).fetchone()[0],
        )


def _counts(conn: psycopg.Connection) -> dict[str, int]:
    tables = [
        r[0]
        for r in conn.execute(
            "SELECT c.relname FROM pg_class c JOIN pg_namespace n ON n.oid = c.relnamespace"
            " WHERE n.nspname = 'ontaix' AND c.relkind = 'r' ORDER BY 1"
        )
    ]
    return {
        t: conn.execute(f'SELECT count(*) FROM ontaix."{t}"').fetchone()[0]  # noqa: S608
        for t in tables
    }


def _rows(url: str, query: str, *params: object) -> list[tuple[Any, ...]]:
    with psycopg.connect(url) as conn:
        conn.execute("SET search_path TO ontaix, public")
        return conn.execute(query, params).fetchall()


# proves: US-025/C3 [part]
def test_each_organization_has_one_workspace_with_its_name(upgraded: Upgraded) -> None:
    """US-025: after the upgrade each organization has one workspace."""
    workspaces = _rows(upgraded.url, "SELECT tenant_id, name FROM workspace ORDER BY tenant_id")
    assert workspaces == upgraded.tenants


# proves: US-025/C3 [part]
# proves: FR-MOD-13
def test_each_company_is_an_ontology_item_with_its_name_and_description(
    upgraded: Upgraded,
) -> None:
    """US-025: each company is an ontology item of its organization's workspace, with its name,
    its description and its identifier."""
    ontologies = _rows(
        upgraded.url,
        "SELECT o.id, o.tenant_id, o.key, i.name, i.description, o.position, o.is_home,"
        " o.learning, o.language, i.created_at FROM ontology o"
        " JOIN item i ON i.id = o.id AND i.type = 'ontology' ORDER BY o.id",
    )
    assert ontologies == upgraded.companies
    placed = _rows(
        upgraded.url,
        "SELECT i.tenant_id, w.tenant_id FROM item i JOIN workspace w ON w.id = i.workspace_id",
    )
    assert len(placed) == len(upgraded.companies)
    assert all(item_tenant == workspace_tenant for item_tenant, workspace_tenant in placed)
    assert _rows(upgraded.url, "SELECT to_regclass('ontaix.company')") == [(None,)]


# proves: US-025/C3 [part]
# proves: FR-MOD-13
def test_no_company_cell_remains(upgraded: Upgraded) -> None:
    """US-025: the company cell is gone, with the relationships that tied it to the model."""
    assert _rows(upgraded.url, "SELECT count(*) FROM concept WHERE kind = 'root'") == [(0,)]
    cells = list(upgraded.cells)
    assert _rows(
        upgraded.url,
        "SELECT count(*) FROM concept WHERE id = ANY(%s)",
        cells,
    ) == [(0,)]
    assert _rows(
        upgraded.url,
        "SELECT count(*) FROM relation WHERE a_id = ANY(%s) OR b_id = ANY(%s)",
        cells,
        cells,
    ) == [(0,)]


# proves: US-025/C3 [part]
def test_every_concept_keeps_its_domain_product_and_its_identifier(upgraded: Upgraded) -> None:
    """US-025: every concept is in its ontology and its domain product, under the same id."""
    after = {
        r[0]: r[1:]
        for r in _rows(upgraded.url, "SELECT id, company_id, domain_product_id, label FROM concept")
    }
    assert set(after) == set(upgraded.concepts_before)
    for concept_id, (company_id, product_id, _, _, _, label) in upgraded.concepts_before.items():
        assert after[concept_id] == (company_id, product_id, label)


# proves: US-025/C3 [part] FR-MOD-06
def test_no_concept_of_v1_receives_a_definition(upgraded: Upgraded) -> None:
    """v1 stored no definition: neither `sub` nor `rule` becomes one."""
    rows = _rows(upgraded.url, "SELECT count(*), count(definition) FROM concept")
    assert rows[0][0] > 0 and rows[0][1] == 0


# proves: US-025/C3 [part]
def test_a_concept_born_from_the_company_cell_is_top_level(upgraded: Upgraded) -> None:
    """US-025: a concept born from the company cell has no parent; every other concept keeps
    its parent, its birth relation and its birth action."""
    after = {
        r[0]: r[1:]
        for r in _rows(
            upgraded.url, "SELECT id, parent_id, birth_relation_id, birth_action FROM concept"
        )
    }
    top_level = [c for c, v in upgraded.concepts_before.items() if v[2] in upgraded.cells]
    assert len(top_level) >= 6, "the v1 rows hold concepts born from each company cell"
    for concept_id, (_, _, parent, birth_relation, action, _) in upgraded.concepts_before.items():
        if parent in upgraded.cells:
            assert after[concept_id] == (None, None, None)
        else:
            assert after[concept_id] == (parent, birth_relation, action)
    born_inside = [c for c, v in upgraded.concepts_before.items() if v[2] not in upgraded.cells]
    assert born_inside, "the v1 rows hold concepts born from other concepts"


# proves: US-025/C3 [part]
def test_no_role_is_wider_than_before(upgraded: Upgraded) -> None:
    """US-025 (A-038): every role keeps its name on the same scope, none is added, and each
    Governor or Auditor narrower than the organization is listed for an Administrator."""
    roles_after = _rows(
        upgraded.url,
        "SELECT id, tenant_id, group_id, role::text, scope_kind::text, scope_company_id,"
        " scope_domain_key FROM group_role ORDER BY id",
    )
    assert roles_after == upgraded.roles_before
    narrow = sorted(
        (r[1], r[2], r[3], r[4], r[5], r[6])
        for r in upgraded.roles_before
        if r[3] in ("governor", "auditor") and r[4] != "tenant"
    )
    assert len(narrow) == 4, "the v1 rows hold a narrow Governor and Auditor per organization"
    reported = _rows(
        upgraded.url,
        "SELECT tenant_id, group_id, role::text, scope_kind::text, scope_company_id,"
        " scope_domain_key FROM upgrade_report_entry"
        " WHERE finding = 'role_narrower_than_organization' ORDER BY 1, 2, 3",
    )
    assert sorted(reported) == narrow


# proves: US-025/C3 [part]
def test_nothing_is_lost(upgraded: Upgraded) -> None:
    """US-025: every carried table holds as many rows as before; only the company cells and
    the relations that touched them leave, and nothing else touched them."""
    with psycopg.connect(upgraded.url) as conn:
        after = _counts(conn)
    renamed = {"company": "ontology"}
    for table, count in upgraded.counts_before.items():
        if table in CELL_TABLES or table == "alembic_version":
            continue
        assert after[renamed.get(table, table)] == count, table
    assert upgraded.attributes_on_cells == 0
    cell_relations = sum(
        1 for a, b in upgraded.relations_before.values() if {a, b} & upgraded.cells
    )
    assert cell_relations > 0
    assert after["concept"] == upgraded.counts_before["concept"] - len(upgraded.cells)
    assert after["relation"] == upgraded.counts_before["relation"] - cell_relations
    assert set(after) - set(upgraded.counts_before) == NEW_TABLES | {"ontology"}
    assert after["item"] == upgraded.counts_before["company"]


# proves: US-007/C2
# proves: NFR-SEC-01 [part]
def test_tenant_isolation_holds_on_the_new_tables(upgraded: Upgraded) -> None:
    """US-007: the application role sees the workspaces, items, ontologies and report entries
    of its own organization only, and none without one."""
    first, second = (t[0] for t in upgraded.tenants)
    with psycopg.connect(upgraded.url) as conn:
        conn.execute("SET ROLE ontaix_app")
        for table in ("workspace", "item", "ontology", "upgrade_report_entry"):
            unset = conn.execute(f"SELECT count(*) FROM ontaix.{table}").fetchone()[0]  # noqa: S608
            assert unset == 0, table
        conn.execute("SELECT set_config('ontaix.tenant_id', %s, true)", (str(first),))
        for table in ("workspace", "item", "ontology", "upgrade_report_entry"):
            tenants = {
                r[0]
                for r in conn.execute(f"SELECT tenant_id FROM ontaix.{table}")  # noqa: S608
            }
            assert tenants == {first}, table
        with pytest.raises(psycopg.errors.InsufficientPrivilege):
            conn.execute(
                "INSERT INTO ontaix.workspace (tenant_id, name) VALUES (%s, 'Elsewhere')",
                (str(second),),
            )


@pytest_asyncio.fixture(loop_scope="session")
async def api_on_upgraded(upgraded: Upgraded, migrated_database: str) -> AsyncIterator[str]:
    """The API's engine on the upgraded database for one test; the shared one is restored."""
    await db_client.dispose_engine()
    db_client.configure_engine(upgraded.url)
    try:
        yield upgraded.url
    finally:
        await db_client.dispose_engine()
        db_client.configure_engine(migrated_database)


# proves: US-025/C3 US-025/C4 [part]
@pytest.mark.asyncio(loop_scope="session")
async def test_the_api_serves_the_upgraded_workspace_and_its_ontologies(
    client: httpx.AsyncClient, upgraded: Upgraded, api_on_upgraded: str
) -> None:
    """US-025: Workspaces opens on the upgraded workspace, which lists the ontologies; the
    upgrade report is for an Administrator; a concept taught at the top of an ontology is
    written with no parent."""
    tenant_id = upgraded.tenants[0][0]
    (slug,) = _rows(upgraded.url, "SELECT slug FROM tenant WHERE id = %s", tenant_id)[0]
    admin = {"X-Ontaix-User": f"admin@{slug}.test"}
    builder = {"X-Ontaix-User": f"builder@{slug}.test"}

    workspaces = await client.get(f"{V2}/workspaces", headers=admin)
    assert workspaces.status_code == 200, workspaces.text
    listed_workspaces = assert_answer("get", "/v2/workspaces", workspaces)["items"]
    assert [w["name"] for w in listed_workspaces] == [upgraded.tenants[0][1]]
    workspace_id = workspaces.json()["items"][0]["id"]

    ontologies = await client.get(
        f"{V2}/ontologies", params={"filter[workspaceId]": workspace_id}, headers=admin
    )
    assert ontologies.status_code == 200, ontologies.text
    listed = assert_answer("get", "/v2/ontologies", ontologies)["items"]
    expected = [
        (str(c[0]), c[3], c[4])
        for c in sorted(upgraded.companies, key=lambda c: c[9])
        if c[1] == tenant_id
    ]
    assert [(o["item"]["id"], o["item"]["name"], o["item"]["description"]) for o in listed] == (
        expected
    )
    home = next(o for o in listed if o["item"]["id"] == expected[0][0])
    concepts_before = sum(
        1 for v in upgraded.concepts_before.values() if str(v[0]) == home["item"]["id"]
    )
    assert home["counts"]["concepts"] == concepts_before
    assert len(home["domainProducts"]) == 9

    report = await client.get(f"{V2}/upgrade-report", headers=admin)
    assert report.status_code == 200, report.text
    page = assert_answer("get", "/v2/upgrade-report", report)
    assert (page["page"], page["pageSize"], page["total"]) == (1, 40, 2)
    groups = dict(
        _rows(upgraded.url, "SELECT id, name FROM user_group WHERE tenant_id = %s", tenant_id)
    )
    names = {c[0]: c[3] for c in upgraded.companies}
    narrow = sorted(
        (str(r[2]), groups[r[2]], r[3], str(r[5]) if r[5] else None, r[6])
        for r in upgraded.roles_before
        if r[1] == tenant_id and r[3] in ("governor", "auditor") and r[4] != "tenant"
    )
    assert (
        sorted(
            (
                e["group"]["id"],
                e["group"]["name"],
                e["role"],
                e["scopeOntologyId"],
                e["scopeDomainKey"],
            )
            for e in page["items"]
        )
        == narrow
    )
    assert sorted(
        (e["role"], e["scopeKind"], e["scopeOntologyName"]) for e in page["items"]
    ) == sorted(
        (role, "ontology" if company else "domain", names[uuid.UUID(company)] if company else None)
        for _, _, role, company, _ in narrow
    )
    first = await client.get(f"{V2}/upgrade-report", params={"pageSize": 1}, headers=admin)
    second = await client.get(
        f"{V2}/upgrade-report", params={"page": 2, "pageSize": 1}, headers=admin
    )
    one, two = (assert_answer("get", "/v2/upgrade-report", r) for r in (first, second))
    assert (one["total"], two["total"], len(one["items"]), len(two["items"])) == (2, 2, 1, 1)
    assert [one["items"][0], two["items"][0]] == page["items"]
    refused = await client.get(f"{V2}/upgrade-report", headers=builder)
    assert refused.status_code == 403
    assert_answer("get", "/v2/upgrade-report", refused)

    taught = await client.post(
        "/concepts",
        json={
            "type": "concept",
            "companyId": home["item"]["id"],
            "parentId": home["item"]["id"],
            "label": "Carrier",
            "domainKey": "logistics",
            "action": "uses",
        },
        headers=builder,
    )
    assert taught.status_code == 202, taught.text
    concept = taught.json()["artefacts"]["concepts"][0]
    assert concept["parentId"] is None
    assert taught.json()["artefacts"]["relations"] == []
