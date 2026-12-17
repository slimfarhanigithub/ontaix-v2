"""Writes `v1_data.sql`: the rows of a v1 database, made by v1's own code.

The v1 code is the API of the foundation commit (66630ca), the last one with companies:

    git archive 66630ca apps/api contracts | tar -x -C <folder>
    cd <folder>/apps/api
    <this repository>/apps/api/.venv/Scripts/python.exe <this file> <output .sql>

The script starts an embedded PostgreSQL, builds the schema with v1's migrations, and creates
two organizations with v1's test fixture (`tests.conftest.make_tenant`: a home company with its
company cell and one user per role) and v1's API (proposals approved by a Governor, a second
company, an equivalence, a taught attribute, a pending concept, roles narrower than the
organization). Then it dumps the rows of the `ontaix` schema with `pg_dump`, without the
reference data the schema itself inserts. Nothing is invented by hand: every row is one v1 wrote.
"""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

import httpx
import pgserver

DUMP_EXCLUDED = ("ontaix.domain_template", "ontaix.connector_type", "ontaix.alembic_version")


async def _build(database_url: str) -> None:
    from tests.conftest import TenantFixture, make_tenant

    from app.clients import db_client
    from app.main import app
    from app.migrations.runner import upgrade_to_head
    from app.models.storage.base import RoleName, ScopeKind
    from app.repositories import (
        group_member_repository,
        group_role_repository,
        user_group_repository,
    )

    upgrade_to_head(database_url)
    db_client.configure_engine(database_url)
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test/api/v1") as client:
        for _ in range(2):
            tenant: TenantFixture = await make_tenant()
            await _model(client, tenant)
            async with db_client.get_platform_session_factory()() as s:
                narrow = (
                    ("ontology governors", RoleName.GOVERNOR, ScopeKind.COMPANY),
                    ("sales auditors", RoleName.AUDITOR, ScopeKind.DOMAIN),
                    ("sales owners", RoleName.OWNER, ScopeKind.DOMAIN),
                )
                for name, role, kind in narrow:
                    group = await user_group_repository.create(s, tenant.tenant_id, name, "")
                    await group_member_repository.add(
                        s, tenant.tenant_id, group.id, tenant.outsider.user_id
                    )
                    await group_role_repository.create(
                        s,
                        tenant_id=tenant.tenant_id,
                        group_id=group.id,
                        role=role,
                        scope_kind=kind,
                        scope_company_id=tenant.company_id if kind is ScopeKind.COMPANY else None,
                        scope_domain_key="sales" if kind is ScopeKind.DOMAIN else None,
                    )
                await s.commit()
    await db_client.dispose_engine()


async def _model(client: httpx.AsyncClient, tenant) -> None:
    company = str(tenant.company_id)
    root = str(tenant.root_id)

    async def propose(drafts: list[dict]) -> None:
        response = await client.post(
            "/proposals/batch", json={"drafts": drafts}, headers=tenant.builder.headers
        )
        assert response.status_code == 202, response.text

    async def approve_all() -> None:
        response = await client.post("/proposals/approve-all", headers=tenant.governor.headers)
        assert response.status_code == 200, response.text

    def concept(parent: dict, label: str, domain: str, action: str, **extra: object) -> dict:
        return {
            "type": "concept",
            "companyId": company,
            "label": label,
            "domainKey": domain,
            "action": action,
            **parent,
            **extra,
        }

    await propose(
        [
            concept({"parentId": root}, "Plant", "production", "operates"),
            concept({"parentId": root}, "Customer", "sales", "serves"),
            concept({"parentId": root}, "Supplier", "supply", "buys from"),
        ]
    )
    await approve_all()
    await propose(
        [
            concept({"parentLabel": "Plant"}, "Machine", "production", "has"),
            concept({"parentLabel": "Customer"}, "Order", "sales", "places", reverse=True),
            {
                "type": "spec",
                "companyId": company,
                "parentLabel": "Customer",
                "label": "Large customer",
                "rule": "more than 1 M EUR a year",
                "domainKey": "sales",
            },
        ]
    )
    await approve_all()
    await propose(
        [
            {
                "type": "relation",
                "companyId": company,
                "aLabel": "Machine",
                "bLabel": "Supplier",
                "action": "is supplied by",
            },
            {
                "type": "attr",
                "conceptLabel": "Machine",
                "companyId": company,
                "name": "rated power",
                "attributeType": "number",
                "value": "75.5",
            },
        ]
    )
    await approve_all()
    created = await client.post(
        "/companies",
        json={
            "name": f"Second {uuid.uuid4().hex[:6]}",
            "sub": "a second line of business",
            "start": "one_cell",
        },
        headers=tenant.admin.headers,
    )
    assert created.status_code == 201, created.text
    other = created.json()
    await propose(
        [
            {
                "type": "concept",
                "companyId": other["company"]["id"],
                "parentId": other["root"]["id"],
                "label": "Valve",
                "domainKey": "production",
                "action": "makes",
            }
        ]
    )
    await approve_all()
    scene = (await client.get("/scene", headers=tenant.governor.headers)).json()
    valve = next(n for n in scene["nodes"] if n["label"] == "Valve")
    machine = next(n for n in scene["nodes"] if n["label"] == "Machine")
    equivalence = await client.post(
        "/equivalences",
        json={"aId": machine["id"], "bId": valve["id"]},
        headers=tenant.builder.headers,
    )
    assert equivalence.status_code == 202, equivalence.text
    await approve_all()
    await propose(
        [
            concept({"parentId": root}, "Warehouse", "logistics", "runs"),
            concept({"parentLabel": "Order"}, "Invoice", "finance", "is billed by"),
        ]
    )


def main(output: Path) -> int:
    folder = Path(tempfile.mkdtemp(prefix="ontaix-v1-"))
    server = pgserver.get_server(folder / "pgdata", cleanup_mode="delete")
    try:
        url = server.get_uri()
        os.environ.update(
            ONTAIX_ENVIRONMENT="dev",
            ONTAIX_DEV_IDENTITY_HEADER="true",
            ONTAIX_DATABASE_URL=url,
        )
        if sys.platform == "win32":
            asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
        asyncio.run(_build(url))
        pg_dump = Path(pgserver.__file__).parent / "pginstall" / "bin" / "pg_dump"
        excluded = [f"--exclude-table-data={t}" for t in DUMP_EXCLUDED]
        dump = subprocess.run(
            [
                str(pg_dump),
                "--data-only",
                "--schema=ontaix",
                "--column-inserts",
                "--no-owner",
                "--disable-triggers",
                *excluded,
                url,
            ],
            check=True,
            capture_output=True,
            text=True,
            encoding="utf-8",
        )
        output.write_text(dump.stdout, encoding="utf-8", newline="\n")
    finally:
        server.cleanup()
    return 0


if __name__ == "__main__":
    sys.path.insert(0, os.getcwd())
    sys.exit(main(Path(sys.argv[1])))
