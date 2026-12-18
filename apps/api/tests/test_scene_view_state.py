"""`viewState.coverage` of the scene: no operation writes a stored coverage flag, so the scene
gives the organization's own setting, `coverageDefault`, which its Administrator changes."""

from __future__ import annotations

import httpx
import pytest

from tests.conftest import TenantFixture


@pytest.mark.asyncio(loop_scope="session")
async def test_the_coverage_of_the_scene_is_the_organization_setting(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    assert await _coverage(client, tenant) == {False}

    changed = await client.patch(
        "/settings", json={"coverageDefault": True}, headers=tenant.admin.headers
    )

    assert changed.status_code == 200, changed.text
    assert changed.json()["coverageDefault"] is True
    assert await _coverage(client, tenant) == {True}


async def _coverage(client: httpx.AsyncClient, tenant: TenantFixture) -> set[bool]:
    seen = set()
    for persona in (tenant.admin, tenant.builder, tenant.governor, tenant.owner):
        scene = await client.get("/scene", headers=persona.headers)
        assert scene.status_code == 200, scene.text
        seen.add(scene.json()["viewState"]["coverage"])
    return seen
