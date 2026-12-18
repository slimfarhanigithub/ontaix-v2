"""The kind and the action of an organization's audit entry: every kind the API writes is a kind
of the contract, and an entry mirrored from the platform log (kinds `auth` and `platform`) names
the platform action it copies, so that an entry with no detail still names its event. Every
other kind, and a mirrored entry written before the action was stored, has none."""

# proves: US-007/C1 [file]

from __future__ import annotations

import re
import uuid
from collections.abc import Callable
from typing import Any, get_args

import httpx
import jsonschema
import pytest
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.api.actor import Actor
from app.models.api.audit_kind import AuditKind
from app.models.api.platform_action import PlatformAction
from app.models.storage.base import ProposalType
from app.services import audit_service
from tests.auth_helpers import (
    create_member,
    create_organization,
    group_ids,
    platform_execute,
    platform_rows,
    ready_member,
    signed_in,
)
from tests.conftest import AccountFixture, Browser, TenantFixture, generated_password, make_tenant
from tests.contract_answers import _served_spec, assert_answer

MIRRORED_KINDS = {"auth", "platform"}


def entry_property_schema(name: str) -> dict[str, Any]:
    spec = _served_spec()
    return {
        **spec["components"]["schemas"]["AuditEntryV1"]["properties"][name],
        "components": spec["components"],
    }


def contract_entries(response: httpx.Response) -> list[dict[str, Any]]:
    """The entries of `GET /audit`, once the `kind`, `action` and `detail` of each one are
    checked against the contract's `AuditEntryV1`. The actor is left out: a system or platform
    actor is served with a null id and name, which `Actor` does not allow, a defect outside this
    change."""
    assert response.status_code == 200, response.text
    items = response.json()["items"]
    for name in ("kind", "action", "detail"):
        validator = jsonschema.Draft202012Validator(entry_property_schema(name))
        for item in items:
            assert name in item, f"{name} is missing from an entry"
            validator.validate(item[name])
    return items


async def appended_events(tenant_id: object) -> list[dict[str, Any]]:
    rows = await platform_rows(
        "SELECT payload FROM ontaix.outbox WHERE tenant_id = :t AND aggregate = 'audit'"
        " AND action = 'appended' ORDER BY id",
        t=tenant_id,
    )
    return [r[0] for r in rows]


async def administrator_of_new_organization(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> tuple[Browser, Browser, dict[str, Any]]:
    admin = await signed_in(browsers(), super_admin)
    org = await create_organization(admin)
    administrators = await group_ids(admin, org["id"], "Administrators")
    browser, _ = await ready_member(
        browsers(), await create_member(admin, org["id"], administrators)
    )
    return admin, browser, org


# The vocabularies.


def test_the_kinds_the_api_writes_are_the_kinds_of_the_contract() -> None:
    kinds = _served_spec()["components"]["schemas"]["AuditEntryV1"]["properties"]["kind"]["enum"]

    assert set(get_args(AuditKind)) == set(kinds)
    assert {t.value for t in ProposalType} <= set(kinds)


def test_the_platform_actions_are_the_actions_of_the_contract() -> None:
    actions = _served_spec()["components"]["schemas"]["PlatformAction"]["enum"]

    assert set(get_args(PlatformAction)) == set(actions)


async def test_an_entry_of_a_kind_outside_the_contract_is_refused(
    session: AsyncSession, tenant: TenantFixture
) -> None:
    with pytest.raises(ValueError, match="not a kind of the audit log"):
        await audit_service.record(
            session,
            tenant.tenant_id,
            Actor(kind="system"),
            "roles_changed",
            "x",
            True,
            company_ids=[],
        )


async def test_an_action_is_refused_on_an_entry_of_another_kind(
    session: AsyncSession, tenant: TenantFixture
) -> None:
    with pytest.raises(ValueError, match="only an auth or platform entry"):
        await audit_service.record(
            session,
            tenant.tenant_id,
            Actor(kind="system"),
            "setting",
            "x",
            True,
            company_ids=[],
            action="sign_in",
        )


# The column.


async def test_the_column_holds_exactly_the_platform_actions(migrated_database: str) -> None:
    rows = await platform_rows(
        "SELECT pg_get_constraintdef(oid) FROM pg_constraint"
        " WHERE conname = 'audit_entry_action_check'"
    )

    assert len(rows) == 1
    allowed = set(re.findall(r"'([a-z_]+)'::text", rows[0][0])) - MIRRORED_KINDS
    assert allowed == set(get_args(PlatformAction))


async def test_the_column_refuses_an_action_on_an_entry_of_another_kind(
    tenant: TenantFixture,
) -> None:
    with pytest.raises(DBAPIError):
        await platform_execute(
            "INSERT INTO ontaix.audit_entry (tenant_id, actor_kind, kind, what, ok, action)"
            " VALUES (:t, 'system', 'setting', 'x', true, 'sign_in')",
            t=tenant.tenant_id,
        )


async def test_the_column_refuses_an_action_the_platform_log_does_not_have(
    tenant: TenantFixture,
) -> None:
    with pytest.raises(DBAPIError):
        await platform_execute(
            "INSERT INTO ontaix.audit_entry (tenant_id, actor_kind, kind, what, ok, action)"
            " VALUES (:t, 'system', 'auth', 'x', true, 'signed_in')",
            t=tenant.tenant_id,
        )


async def test_a_mirrored_entry_written_without_an_action_is_served_with_null(
    client: httpx.AsyncClient,
) -> None:
    tenant = await make_tenant()
    await platform_execute(
        "INSERT INTO ontaix.audit_entry (tenant_id, actor_kind, kind, what, ok)"
        " VALUES (:t, 'system', 'platform', 'Organization entered', true)",
        t=tenant.tenant_id,
    )

    response = await client.get("/audit", headers=tenant.admin.headers)

    items = contract_entries(response)
    assert [i["action"] for i in items if i["kind"] == "platform"] == [None]


# Served.


async def test_a_mirrored_sign_in_without_a_detail_names_its_action(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    _, browser, org = await administrator_of_new_organization(browsers, super_admin)

    items = contract_entries(await browser.call("GET", "/audit?pageSize=200"))

    signed = [i for i in items if i["kind"] == "auth" and i["action"] == "sign_in"]
    assert signed and all(i["detail"] is None for i in signed)
    assert any(i["kind"] == "auth" and i["action"] == "password_changed" for i in items)
    assert any(i["kind"] == "platform" and i["action"] == "account_created" for i in items)
    assert all(i["action"] is not None for i in items if i["kind"] in MIRRORED_KINDS)


async def test_a_mirrored_entry_with_a_detail_names_the_action_of_its_detail(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin, browser, org = await administrator_of_new_organization(browsers, super_admin)
    member = await create_member(admin, org["id"])
    await browsers().sign_in(member.email, generated_password())
    await admin.call(
        "POST",
        f"/admin/organizations/{org['id']}/support-session",
        json={"reason": "Reading the log"},
    )

    items = contract_entries(await browser.call("GET", "/audit?pageSize=200"))

    detailed = [i for i in items if i["kind"] in MIRRORED_KINDS and i["detail"] is not None]
    assert {i["action"] for i in detailed} >= {"sign_in_failed", "support_session_started"}
    assert all(i["detail"]["kind"] == i["action"] for i in detailed)


async def test_an_entry_of_any_other_kind_is_served_without_an_action(
    client: httpx.AsyncClient,
) -> None:
    tenant = await make_tenant()
    current = (await client.get("/settings", headers=tenant.admin.headers)).json()
    changed = await client.patch(
        "/settings", json={"voice": not current["voice"]}, headers=tenant.admin.headers
    )
    assert changed.status_code == 200, changed.text

    response = await client.get("/audit?pageSize=200", headers=tenant.admin.headers)

    items = assert_answer("get", "/v1/audit", response)["items"]
    assert contract_entries(response) == items
    assert "setting" in {i["kind"] for i in items}
    assert all(i["action"] is None for i in items)


async def test_a_member_added_to_a_group_is_served_without_an_action(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    _, browser, _ = await administrator_of_new_organization(browsers, super_admin)

    items = contract_entries(await browser.call("GET", "/audit?pageSize=200"))

    others = [i for i in items if i["kind"] not in MIRRORED_KINDS]
    assert "groups" in {i["kind"] for i in others}
    assert all(i["action"] is None for i in others)


async def test_the_appended_event_carries_the_action_of_the_entry(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    _, _, org = await administrator_of_new_organization(browsers, super_admin)

    events = await appended_events(uuid.UUID(org["id"]))

    assert any(e["kind"] == "auth" and e["action"] == "sign_in" for e in events)
    assert all(e["action"] is None for e in events if e["kind"] not in MIRRORED_KINDS)
    assert all(e["action"] is not None for e in events if e["kind"] in MIRRORED_KINDS)
