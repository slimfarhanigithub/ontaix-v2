"""The actor of an organization's audit entry, as `GET /audit` serves it, matches the contract:
a platform actor carries the operator's account identifier and the account's name, resolved
when the log is read (null only once the account is erased); the system actor carries neither.
No `what` sentence of the platform log or of an organization's copy holds an email: a person is
named by identifier only."""

# proves: US-007/C1 [file]

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Any

import httpx
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.clients import db_client
from app.services import auth_upkeep_service, super_admin_service
from tests.auth_helpers import (
    create_member,
    create_organization,
    group_ids,
    platform_execute,
    platform_rows,
    signed_in,
)
from tests.conftest import (
    AccountFixture,
    Browser,
    TenantFixture,
    generated_password,
    make_tenant,
    run_as_owner,
)
from tests.contract_answers import assert_answer
from tests.test_organization_access import fresh_super_admin

EMAIL = "@"


async def entered_and_expired(admin: Browser, tenant_id: uuid.UUID) -> None:
    """The operator enters the organization and the hour ends unseen: the upkeep sweep audits
    the end with the system as actor."""
    response = await admin.call("POST", f"/admin/organizations/{tenant_id}/enter")
    assert response.status_code == 200, response.text
    await platform_execute(
        "UPDATE ontaix.auth_session SET acting_until = now() - interval '1 second'"
        " WHERE token_hash = sha256(convert_to(:t, 'UTF8'))",
        t=admin.cookie(),
    )
    assert (await admin.call("GET", "/auth/session")).json()["acting"] is None
    await auth_upkeep_service.run_once()


async def audit_page(client: httpx.AsyncClient, tenant: TenantFixture) -> list[dict[str, Any]]:
    response = await client.get("/audit?pageSize=200", headers=tenant.admin.headers)
    assert response.status_code == 200, response.text
    return assert_answer("GET", "/v1/audit", response)["items"]


async def account_name(account_id: uuid.UUID) -> str:
    rows = await platform_rows("SELECT name FROM ontaix.account WHERE id = :a", a=account_id)
    return rows[0][0]


async def test_platform_and_system_actors_answer_as_the_contract_says(
    browsers: Callable[[], Browser], super_admin: AccountFixture, client: httpx.AsyncClient
) -> None:
    tenant = await make_tenant()
    admin = await signed_in(browsers(), super_admin)

    await entered_and_expired(admin, tenant.tenant_id)

    items = await audit_page(client, tenant)
    platform = [i for i in items if i["actor"]["kind"] == "platform"]
    system = [i for i in items if i["actor"]["kind"] == "system"]
    assert platform and system, items
    name = await account_name(super_admin.account_id)
    assert all(
        i["actor"]["id"] == str(super_admin.account_id) and i["actor"]["name"] == name
        for i in platform
    ), platform
    assert all(i["actor"]["id"] is None and i["actor"]["name"] is None for i in system), system


async def test_an_erased_operator_keeps_his_identifier_and_loses_his_name(
    browsers: Callable[[], Browser], client: httpx.AsyncClient
) -> None:
    tenant = await make_tenant()
    operator = await fresh_super_admin()
    admin = await signed_in(browsers(), operator)
    entered = await admin.call("POST", f"/admin/organizations/{tenant.tenant_id}/enter")
    assert entered.status_code == 200, entered.text

    async def erase(session: AsyncSession) -> None:
        await session.execute(
            text("DELETE FROM ontaix.account WHERE id = :a"), {"a": operator.account_id}
        )

    await run_as_owner(erase)

    items = await audit_page(client, tenant)
    platform = [i for i in items if i["actor"]["kind"] == "platform"]
    assert platform, items
    assert all(
        i["actor"]["id"] == str(operator.account_id) and i["actor"]["name"] is None
        for i in platform
    ), platform


async def test_no_audit_sentence_holds_an_email(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    org = await create_organization(admin)
    builders, members = await group_ids(admin, org["id"], "Builders", "Members")
    member = await create_member(admin, org["id"], [builders])
    base = f"/admin/organizations/{org['id']}/users/{member.user_id}"
    for method, path, body in (
        ("PATCH", base, {"name": "Renamed", "groupIds": [members]}),
        ("POST", f"{base}/disable", None),
        ("POST", f"{base}/enable", None),
        ("PUT", f"{base}/password", {"newPassword": generated_password()}),
        ("DELETE", base, None),
    ):
        response = await admin.call(method, path, json=body)
        assert response.status_code in (200, 204), (path, response.text)
    added = await admin.call(
        "POST",
        f"/admin/organizations/{org['id']}/memberships",
        json={"email": member.email, "groupIds": []},
    )
    assert added.status_code == 201, added.text
    operator = await fresh_super_admin()
    await run_as_owner(
        lambda s: super_admin_service.set_password(s, member.email, generated_password())
    )

    sentences = await platform_rows(
        "SELECT what FROM ontaix.platform_audit_entry WHERE target_account_id IN (:m, :o)"
        " UNION ALL SELECT what FROM ontaix.audit_entry WHERE tenant_id = :t",
        m=member.account_id,
        o=operator.account_id,
        t=org["id"],
    )
    whats = [s[0] for s in sentences]
    assert len(whats) >= 9, whats
    assert not [w for w in whats if EMAIL in w], whats
    for expected in (
        f"Account {member.account_id} created",
        f"Account {member.account_id} updated",
        f"Account {member.account_id} disabled in the organization",
        f"Account {member.account_id} enabled in the organization",
        f"Password of {member.account_id} reset",
        f"Account {member.account_id} removed from the organization",
        f"Account {member.account_id} added to the organization",
        f"Super admin {operator.account_id} created from the admin command line",
        f"Password of {member.account_id} set from the admin command line",
    ):
        assert expected in whats, (expected, whats)


async def operator_names(tenant_id: uuid.UUID | None, *ids: uuid.UUID) -> list[Any]:
    """What `ontaix.platform_operator_names` answers on the application role, bound to
    `tenant_id`, or bound to no organization when it is None."""
    opened = (
        db_client.tenant_session(tenant_id)
        if tenant_id is not None
        else db_client.get_session_factory()()
    )
    async with opened as s:
        rows = await s.execute(
            text("SELECT id, name FROM ontaix.platform_operator_names(:ids)"), {"ids": list(ids)}
        )
        return list(rows.all())


async def test_the_operator_names_read_only_the_operators_of_the_bound_organization(
    browsers: Callable[[], Browser],
) -> None:
    here, elsewhere = await make_tenant(), await make_tenant()
    operator = await fresh_super_admin()
    admin = await signed_in(browsers(), operator)
    entered = await admin.call("POST", f"/admin/organizations/{elsewhere.tenant_id}/enter")
    assert entered.status_code == 200, entered.text
    name = await account_name(operator.account_id)

    assert await operator_names(elsewhere.tenant_id, operator.account_id) == [
        (operator.account_id, name)
    ]
    # He acted only in the other organization: nothing names him here.
    assert await operator_names(here.tenant_id, operator.account_id) == []
    # Bound to no organization, nothing is read.
    assert await operator_names(None, operator.account_id) == []


async def test_the_operator_names_never_name_a_member_account(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    org = await create_organization(admin)
    member = await create_member(admin, org["id"])

    async def name_member_as_platform_actor(session: AsyncSession) -> None:
        await session.execute(
            text(
                "INSERT INTO ontaix.audit_entry (tenant_id, actor_kind, actor_account_id, kind,"
                " what, ok) VALUES (:t, 'platform', :a, 'platform', 'probe', true)"
            ),
            {"t": org["id"], "a": member.account_id},
        )

    await run_as_owner(name_member_as_platform_actor)

    assert await operator_names(uuid.UUID(org["id"]), member.account_id) == []
    assert await operator_names(uuid.UUID(org["id"]), super_admin.account_id) == [
        (super_admin.account_id, await account_name(super_admin.account_id))
    ]
