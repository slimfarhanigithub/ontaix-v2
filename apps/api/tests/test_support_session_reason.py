"""The reason of a support session: text the operator typed, kept in its own erasable row and
never in an append-only log. Both logs store its identifier; the platform log, the
organization's log and the operator's session read the text from the row when they are served,
and serve null once the row is erased. The organization reads only its own rows and writes none.
"""

# proves: US-007/C1 [file]

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError

from app.clients import db_client
from tests.auth_helpers import (
    create_member,
    create_organization,
    group_ids,
    platform_execute,
    platform_rows,
    ready_member,
    signed_in,
)
from tests.conftest import AccountFixture, Browser, make_tenant
from tests.contract_answers import assert_answer
from tests.test_audit_detail import organization_log_details, served_platform_log


def marker() -> str:
    return f"Ticket {uuid.uuid4().hex[:12]}"


async def start_support(admin: Browser, tenant_id: object, reason: str) -> None:
    response = await admin.call(
        "POST", f"/admin/organizations/{tenant_id}/support-session", json={"reason": reason}
    )
    assert response.status_code == 200, response.text


async def stored_reasons(tenant_id: object) -> list[Any]:
    return await platform_rows(
        "SELECT id, tenant_id, account_id, reason, erased_at"
        " FROM ontaix.support_session_reason WHERE tenant_id = :t ORDER BY created_at",
        t=tenant_id,
    )


async def erase(reason_id: object) -> None:
    await platform_execute(
        "UPDATE ontaix.support_session_reason SET reason = NULL, erased_at = now() WHERE id = :r",
        r=reason_id,
    )


async def administrator_of(
    browsers: Callable[[], Browser], admin: Browser, org_id: object
) -> Browser:
    administrators = await group_ids(admin, org_id, "Administrators")
    browser, _ = await ready_member(browsers(), await create_member(admin, org_id, administrators))
    return browser


async def test_the_reason_is_in_its_own_row_and_in_neither_log(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    tenant = await make_tenant()
    reason = marker()

    await start_support(admin, tenant.tenant_id, reason)

    rows = await stored_reasons(tenant.tenant_id)
    assert [(r[1], r[2], r[3], r[4]) for r in rows] == [
        (tenant.tenant_id, super_admin.account_id, reason, None)
    ]
    expected = {"kind": "support_session_started", "reasonId": str(rows[0][0]), "minutes": 60}
    platform = await platform_rows(
        "SELECT what, detail FROM ontaix.platform_audit_entry"
        " WHERE target_tenant_id = :t AND action = 'support_session_started'",
        t=tenant.tenant_id,
    )
    organization = await platform_rows(
        "SELECT what, detail FROM ontaix.audit_entry"
        " WHERE tenant_id = :t AND detail->>'kind' = 'support_session_started'",
        t=tenant.tenant_id,
    )
    assert [r[1] for r in platform] == [expected]
    assert [r[1] for r in organization] == [expected]
    every_log_row = await platform_rows(
        "SELECT what, detail::text FROM ontaix.platform_audit_entry WHERE target_tenant_id = :t"
        " UNION ALL SELECT what, detail::text FROM ontaix.audit_entry WHERE tenant_id = :t",
        t=tenant.tenant_id,
    )
    assert reason not in str(every_log_row)
    events = await platform_rows(
        "SELECT payload::text FROM ontaix.outbox WHERE tenant_id = :t", t=tenant.tenant_id
    )
    assert reason not in str(events)


async def test_both_logs_and_the_session_serve_the_reason_read_from_its_row(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    org = await create_organization(admin)
    member = await administrator_of(browsers, admin, org["id"])
    reason = marker()

    await start_support(admin, org["id"], reason)

    served = {"kind": "support_session_started", "reason": reason, "minutes": 60}
    platform = await served_platform_log(admin, org["id"])
    assert [i["detail"] for i in platform if i["action"] == "support_session_started"] == [served]
    organization = organization_log_details(await member.call("GET", "/audit?pageSize=200"))
    assert served in [i["detail"] for i in organization]
    session = (await admin.call("GET", "/auth/session")).json()
    assert session["support"]["reason"] == reason


async def test_an_erased_reason_is_served_as_null_and_the_entries_stay(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    org = await create_organization(admin)
    member = await administrator_of(browsers, admin, org["id"])
    await start_support(admin, org["id"], marker())
    ((reason_id, *_),) = await stored_reasons(org["id"])

    await erase(reason_id)

    erased = {"kind": "support_session_started", "reason": None, "minutes": 60}
    platform = await served_platform_log(admin, org["id"])
    assert [i["detail"] for i in platform if i["action"] == "support_session_started"] == [erased]
    organization = organization_log_details(await member.call("GET", "/audit?pageSize=200"))
    assert erased in [i["detail"] for i in organization]
    page = await admin.call("GET", f"/admin/audit?filter[organizationId]={org['id']}")
    assert_answer("get", "/v1/admin/audit", page)
    session = (await admin.call("GET", "/auth/session")).json()
    assert session["support"]["reason"] == ""


async def test_the_reason_row_cannot_be_erased_halfway() -> None:
    tenant = await make_tenant()
    with pytest.raises(DBAPIError):
        await platform_execute(
            "INSERT INTO ontaix.support_session_reason (tenant_id, account_id, reason, erased_at)"
            " VALUES (:t, :a, 'Some reason', now())",
            t=tenant.tenant_id,
            a=uuid.uuid4(),
        )


async def test_the_organization_reads_only_its_own_reasons_and_writes_none(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    a, b = await make_tenant(), await make_tenant()
    await start_support(admin, a.tenant_id, marker())
    await start_support(admin, b.tenant_id, marker())
    ((b_reason_id, *_),) = await stored_reasons(b.tenant_id)

    async with db_client.tenant_session(a.tenant_id) as s:
        own = await s.execute(
            text("SELECT count(*) FROM ontaix.support_session_reason WHERE tenant_id = :a"),
            {"a": a.tenant_id},
        )
        assert own.scalar_one() == 1
        other = await s.execute(
            text("SELECT count(*) FROM ontaix.support_session_reason WHERE tenant_id = :b"),
            {"b": b.tenant_id},
        )
        assert other.scalar_one() == 0
    writes = (
        (
            "INSERT INTO ontaix.support_session_reason (tenant_id, account_id, reason)"
            " VALUES (:a, :x, 'Typed here')"
        ),
        "UPDATE ontaix.support_session_reason SET reason = NULL, erased_at = now()"
        " WHERE tenant_id = :a",
        "DELETE FROM ontaix.support_session_reason WHERE tenant_id = :a",
        "UPDATE ontaix.support_session_reason SET reason = 'Changed' WHERE id = :r",
    )
    for statement in writes:
        async with db_client.tenant_session(a.tenant_id) as s:
            with pytest.raises(DBAPIError, match="permission denied"):
                await s.execute(
                    text(statement), {"a": a.tenant_id, "x": uuid.uuid4(), "r": b_reason_id}
                )
    assert [r[3] is not None for r in await stored_reasons(b.tenant_id)] == [True]


async def test_the_platform_role_cannot_delete_a_reason() -> None:
    tenant = await make_tenant()
    await platform_execute(
        "INSERT INTO ontaix.support_session_reason (tenant_id, account_id, reason)"
        " VALUES (:t, :a, 'Some reason')",
        t=tenant.tenant_id,
        a=uuid.uuid4(),
    )

    with pytest.raises(DBAPIError, match="permission denied"):
        await platform_execute(
            "DELETE FROM ontaix.support_session_reason WHERE tenant_id = :t", t=tenant.tenant_id
        )


async def test_an_entry_written_with_the_reason_as_text_serves_that_text(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    """An entry written before the reason had its own row carries the text in its detail; the
    log is append-only, so the text is served as it was stored, never replaced by a guess."""
    admin = await signed_in(browsers(), super_admin)
    org = await create_organization(admin)
    await platform_execute(
        "INSERT INTO ontaix.platform_audit_entry"
        " (action, ok, what, actor_account_id, target_tenant_id, detail)"
        " VALUES ('support_session_started', true, 'A sentence', :a, :t,"
        " jsonb_build_object('kind', 'support_session_started', 'reason', 'Stored as text',"
        " 'minutes', 60))",
        a=super_admin.account_id,
        t=org["id"],
    )

    platform = await served_platform_log(admin, org["id"])

    assert [i["detail"] for i in platform if i["action"] == "support_session_started"] == [
        {"kind": "support_session_started", "reason": "Stored as text", "minutes": 60}
    ]
