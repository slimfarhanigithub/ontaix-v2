"""A person's profile holds no setting for motion and no choice of language: the product is in
English only, and Animations is one switch of the organization that only its Administrator
changes."""

from __future__ import annotations

import os
import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import httpx
import pytest
import yaml

from app.main import app
from tests.auth_helpers import (
    create_member,
    create_organization,
    group_ids,
    ready_member,
    signed_in,
)
from tests.conftest import AccountFixture, Browser, TenantFixture, make_tenant

# ONTAIX_CONTRACTS_DIR points at another copy of the contracts, for example a branch's.
CONTRACTS = Path(
    os.environ.get("ONTAIX_CONTRACTS_DIR") or Path(__file__).resolve().parents[3] / "contracts"
)
# A field or a path that would hold a person's own motion or language setting.
PERSONAL_SETTING = re.compile(r"language|locale|motion|animation", re.IGNORECASE)
# The shapes that describe the signed-in person: the session's account and `GET /v2/me`.
PERSON_SCHEMAS = ("SessionAccount", "Session", "Me", "MeUser")


# proves: US-007/C3
@pytest.mark.asyncio(loop_scope="session")
async def test_the_profile_has_no_motion_setting_and_no_language_choice(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    """The person read by the session and by `GET /v2/me` carries no motion and no language
    field, and no endpoint under `/auth` sets either."""
    admin = await signed_in(browsers(), super_admin)
    organization = await create_organization(admin)
    member = await create_member(
        admin, organization["id"], await group_ids(admin, organization["id"], "Members")
    )
    browser, _ = await ready_member(browsers(), member)

    session = await browser.call("GET", "/auth/session")
    me = await browser.call("GET", "https://test/api/v2/me")
    assert session.status_code == 200 and me.status_code == 200, (session.text, me.text)
    assert _personal_settings(session.json()["account"]) == []
    assert _personal_settings(me.json()["user"]) == []
    chosen = await browser.call("PUT", "/auth/session/language", json={"language": "fr"})
    assert chosen.status_code in (404, 405), chosen.text


# proves: US-007/C3
def test_neither_the_served_api_nor_its_contract_offers_a_personal_language_or_motion() -> None:
    for name, document in (
        ("served", app.openapi()),
        ("contract", yaml.safe_load((CONTRACTS / "openapi.yaml").read_text(encoding="utf-8"))),
    ):
        paths = [p for p in document["paths"] if "/auth" in p and PERSONAL_SETTING.search(p)]
        assert paths == [], (name, paths)
        schemas = document["components"]["schemas"]
        fields = {
            schema: _personal_settings(schemas[schema].get("properties", {}))
            for schema in PERSON_SCHEMAS
            if schema in schemas
        }
        assert {s: f for s, f in fields.items() if f} == {}, name


# proves: US-007/C3
@pytest.mark.asyncio(loop_scope="session")
async def test_animations_is_one_switch_of_the_organization_for_its_administrator(
    client: httpx.AsyncClient,
) -> None:
    """The Administrator turns Animations off for the whole organization; the scene of every
    role carries it; no other role changes it; another organization keeps its own."""
    tenant, other = await make_tenant(), await make_tenant()
    for persona in (tenant.builder, tenant.governor, tenant.owner, tenant.outsider):
        refused = await client.patch(
            "/settings", json={"animations": False}, headers=persona.headers
        )
        assert refused.status_code == 403, refused.text
    assert await _animations(client, tenant) == {True}

    changed = await client.patch(
        "/settings", json={"animations": False}, headers=tenant.admin.headers
    )

    assert changed.status_code == 200, changed.text
    assert changed.json()["animations"] is False
    assert await _animations(client, tenant) == {False}
    assert await _animations(client, other) == {True}


async def _animations(client: httpx.AsyncClient, tenant: TenantFixture) -> set[bool]:
    """The Animations switch as the scene gives it to each role of the organization."""
    seen = set()
    for persona in (tenant.admin, tenant.builder, tenant.governor, tenant.owner):
        scene = await client.get("/scene", headers=persona.headers)
        assert scene.status_code == 200, scene.text
        seen.add(scene.json()["settings"]["animations"])
    return seen


def _personal_settings(fields: dict[str, Any]) -> list[str]:
    return sorted(name for name in fields if PERSONAL_SETTING.search(name))
