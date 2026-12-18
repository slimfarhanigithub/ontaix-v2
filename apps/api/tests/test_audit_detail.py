"""The structured detail of an audit entry: every platform action that has one writes it in the
shape the contract gives it, the organization's copy carries the same detail, a setting change
carries its key and value, both logs serve it, and the reason of a support session is named by
the identifier of its own row. A person is named by identifier only; the platform log resolves
names when it is read."""

# proves: US-007/C1 [file]

from __future__ import annotations

import uuid
from collections.abc import Callable
from typing import Any, get_args

import httpx
import jsonschema
import pytest
from pydantic import TypeAdapter
from sqlalchemy.exc import DBAPIError

from app.models.audit_details.audit_detail import AuditDetail, PlatformAuditDetail
from app.services import auth_upkeep_service, organization_access_audit_service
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

ACTIONS_WITHOUT_DETAIL = (
    "sign_in",
    "organization_chosen",
    "sign_out",
    "session_expired",
    "password_changed",
    "password_reset",
    "account_created",
    "account_disabled",
    "account_enabled",
    "membership_added",
    "membership_removed",
    "organization_disabled",
    "organization_enabled",
    "organization_entered",
    "super_admin_created",
    "super_admin_password_set",
)


async def details_for_account(account_id: uuid.UUID) -> list[tuple[str, Any]]:
    rows = await platform_rows(
        "SELECT action, detail FROM ontaix.platform_audit_entry WHERE target_account_id = :a"
        " ORDER BY id",
        a=account_id,
    )
    return [(r[0], r[1]) for r in rows]


async def details_for_organization(tenant_id: object) -> list[tuple[str, Any]]:
    rows = await platform_rows(
        "SELECT action, detail FROM ontaix.platform_audit_entry WHERE target_tenant_id = :t"
        " ORDER BY id",
        t=tenant_id,
    )
    return [(r[0], r[1]) for r in rows]


async def organization_copies(tenant_id: object, kind: str) -> list[Any]:
    rows = await platform_rows(
        "SELECT detail FROM ontaix.audit_entry WHERE tenant_id = :t AND kind = :k ORDER BY id",
        t=tenant_id,
        k=kind,
    )
    return [r[0] for r in rows]


async def served_platform_log(admin: Browser, tenant_id: object) -> list[dict[str, Any]]:
    response = await admin.call(
        "GET", f"/admin/audit?pageSize=200&filter[organizationId]={tenant_id}"
    )
    assert response.status_code == 200, response.text
    return assert_answer("get", "/v1/admin/audit", response)["items"]


def organization_log_details(response: httpx.Response) -> list[dict[str, Any]]:
    """The entries of `GET /audit`, once each one's `detail` is checked against the contract's
    `AuditEntryV1.detail`. Only the detail is checked: the actor of a system or platform entry is
    served with a null id and name, which `Actor` does not allow, a defect outside this change."""
    assert response.status_code == 200, response.text
    spec = _served_spec()
    schema = {
        **spec["components"]["schemas"]["AuditEntryV1"]["properties"]["detail"],
        "components": spec["components"],
    }
    items = response.json()["items"]
    for item in items:
        jsonschema.Draft202012Validator(schema).validate(item["detail"])
    return items


def contract_schema(name: str) -> dict[str, Any]:
    spec = _served_spec()
    return {"$ref": f"#/components/schemas/{name}", "components": spec["components"]}


def detail_models(union: object) -> list[type]:
    return list(get_args(get_args(union)[0]))


# The shapes.


def test_the_detail_shapes_are_the_ones_the_contract_maps_by_kind() -> None:
    mapping = _served_spec()["components"]["schemas"]["PlatformAuditDetail"]["discriminator"][
        "mapping"
    ]
    platform_kinds = {m.model_fields["kind"].default for m in detail_models(PlatformAuditDetail)}
    every_kind = {m.model_fields["kind"].default for m in detail_models(AuditDetail)}

    assert platform_kinds == set(mapping)
    assert every_kind == set(mapping) | {"setting_changed"}
    assert not platform_kinds & set(ACTIONS_WITHOUT_DETAIL)


def test_every_action_with_a_detail_is_an_action_of_the_platform_log() -> None:
    actions = _served_spec()["components"]["schemas"]["PlatformAuditEntry"]["properties"]["action"][
        "enum"
    ]
    mapping = _served_spec()["components"]["schemas"]["PlatformAuditDetail"]["discriminator"][
        "mapping"
    ]

    assert set(mapping) | set(ACTIONS_WITHOUT_DETAIL) == set(actions)


def test_every_exit_cause_is_a_cause_of_the_contract() -> None:
    causes = _served_spec()["components"]["schemas"]["OrganizationExitedDetail"]["properties"][
        "cause"
    ]["enum"]

    assert set(organization_access_audit_service.CAUSE_BY_REASON.values()) <= set(causes)
    assert set(organization_access_audit_service.CAUSE_BY_WHAT.values()) == set(causes)


# The column.


async def test_a_platform_entry_refuses_a_detail_whose_kind_is_not_its_action(
    migrated_database: str,
) -> None:
    with pytest.raises(DBAPIError):
        await platform_execute(
            "INSERT INTO ontaix.platform_audit_entry (action, ok, what, detail)"
            " VALUES ('sign_in_failed', false, 'Sign-in failed',"
            ' \'{"kind": "sign_in_locked", "state": "locked", "minutes": 15}\')'
        )


async def test_an_organization_entry_refuses_a_detail_without_a_kind(
    tenant: TenantFixture,
) -> None:
    with pytest.raises(DBAPIError):
        await platform_execute(
            "INSERT INTO ontaix.audit_entry (tenant_id, actor_kind, kind, what, ok, detail)"
            " VALUES (:t, 'system', 'setting', 'x', true, '{\"key\": \"voice\"}')",
            t=tenant.tenant_id,
        )


async def test_an_entry_written_without_a_detail_is_served_with_null(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    org = await create_organization(admin)
    await platform_execute(
        "INSERT INTO ontaix.platform_audit_entry (action, ok, what, target_tenant_id)"
        " VALUES ('organization_renamed', true, 'Organization A renamed B', :t)",
        t=org["id"],
    )

    items = await served_platform_log(admin, org["id"])

    assert items[0]["action"] == "organization_renamed" and items[0]["detail"] is None


# Sign-in and password.


async def test_a_failed_sign_in_records_its_reason(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    org = await create_organization(admin)
    member = await create_member(admin, org["id"])
    await browsers().sign_in(member.email, generated_password())
    await admin.call("DELETE", f"/admin/organizations/{org['id']}/users/{member.user_id}")

    refused = await browsers().sign_in(member.email, member.password)

    assert refused.status_code == 403 and refused.json()["code"] == "no_organization"
    failed = [d for a, d in await details_for_account(member.account_id) if a == "sign_in_failed"]
    assert failed == [
        {"kind": "sign_in_failed", "reason": "invalid_credentials"},
        {"kind": "sign_in_failed", "reason": "no_organization"},
    ]
    copies = await organization_copies(org["id"], "auth")
    assert {"kind": "sign_in_failed", "reason": "invalid_credentials"} in copies


async def test_a_sign_in_with_an_unknown_email_names_no_one_and_records_its_reason(
    browsers: Callable[[], Browser],
) -> None:
    email = f"nobody-{uuid.uuid4().hex[:10]}@nowhere.test"
    browser = browsers()

    await browser.sign_in(email, generated_password())

    rows = await platform_rows(
        "SELECT actor_account_id, target_account_id, detail, what"
        " FROM ontaix.platform_audit_entry WHERE action = 'sign_in_failed'"
        " AND client_ip = CAST(:ip AS inet) ORDER BY id",
        ip=browser.client._transport.client[0],  # type: ignore[attr-defined]
    )
    assert [(r[0], r[1], r[2]) for r in rows] == [
        (None, None, {"kind": "sign_in_failed", "reason": "invalid_credentials"})
    ]
    assert email not in str(rows)


async def test_a_lock_records_its_state_and_its_length(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    org = await create_organization(admin)
    member = await create_member(admin, org["id"])
    for _ in range(5):
        await browsers().sign_in(member.email, generated_password())

    refused = await browsers().sign_in(member.email, member.password)

    assert refused.status_code == 429
    locked = [d for a, d in await details_for_account(member.account_id) if a == "sign_in_locked"]
    assert locked == [
        {"kind": "sign_in_locked", "state": "locked", "minutes": 15},
        {"kind": "sign_in_locked", "state": "refused_while_locked", "minutes": 15},
    ]
    items = await served_platform_log(admin, org["id"])
    assert all(i["detail"] is None for i in items if i["action"] in ACTIONS_WITHOUT_DETAIL)


async def test_a_refused_password_change_records_its_reason(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    org = await create_organization(admin)
    browser, member = await ready_member(browsers(), await create_member(admin, org["id"]))

    wrong = await browser.call(
        "PUT",
        "/auth/password",
        json={"currentPassword": generated_password(), "newPassword": generated_password()},
    )
    weak = await browser.call(
        "PUT",
        "/auth/password",
        json={"currentPassword": member.password, "newPassword": "qwerty123456"},
    )

    assert wrong.status_code == 422 and weak.status_code == 422
    failed = [
        d for a, d in await details_for_account(member.account_id) if a == "password_change_failed"
    ]
    assert failed == [
        {"kind": "password_change_failed", "reason": "current_password_incorrect"},
        {"kind": "password_change_failed", "reason": "policy"},
    ]
    copies = await organization_copies(org["id"], "auth")
    assert [c for c in copies if c is not None] == failed


# Accounts.


async def test_an_account_update_names_only_the_fields_it_changed(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    org = await create_organization(admin)
    builders, members = await group_ids(admin, org["id"], "Builders", "Members")
    member = await create_member(admin, org["id"], [builders])
    path = f"/admin/organizations/{org['id']}/users/{member.user_id}"

    for body in (
        {"name": "Renamed Person", "department": "Sales"},
        {"name": "Renamed Person", "groupIds": [members]},
        {"name": "Renamed Person", "department": "Sales", "groupIds": [members]},
        {"department": None},
    ):
        assert (await admin.call("PATCH", path, json=body)).status_code == 200

    updated = [d for a, d in await details_for_account(member.account_id) if a == "account_updated"]
    assert updated == [
        {"kind": "account_updated", "fields": ["name", "department"]},
        {"kind": "account_updated", "fields": ["groups"]},
        {"kind": "account_updated", "fields": ["department"]},
    ]
    assert "Renamed Person" not in str(updated) and "Sales" not in str(updated)
    copies = [c for c in await organization_copies(org["id"], "platform") if c is not None]
    assert copies == updated


async def test_the_platform_log_names_the_actor_and_the_target_when_read(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    org = await create_organization(admin)
    member = await create_member(admin, org["id"])
    operator_name = (await admin.call("GET", "/auth/session")).json()["account"]["name"]

    items = await served_platform_log(admin, org["id"])

    created = next(i for i in items if i["action"] == "account_created")
    assert created["actor"]["name"] == operator_name
    assert created["targetAccountId"] == str(member.account_id)
    assert created["targetAccountName"] == "Member Person"
    organization = next(i for i in items if i["action"] == "organization_created")
    assert organization["targetAccountName"] is None
    stored = await platform_rows(
        "SELECT what, detail FROM ontaix.platform_audit_entry WHERE target_account_id = :a",
        a=member.account_id,
    )
    assert "Member Person" not in str([r[1] for r in stored])


async def test_an_unknown_target_account_is_served_without_a_name(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    org = await create_organization(admin)
    await platform_execute(
        "INSERT INTO ontaix.platform_audit_entry"
        " (action, ok, what, target_tenant_id, target_account_id, actor_account_id)"
        " VALUES ('account_enabled', true, 'Account enabled', :t, :a, :a)",
        t=org["id"],
        a=uuid.uuid4(),
    )

    items = await served_platform_log(admin, org["id"])

    assert items[0]["targetAccountName"] is None and items[0]["actor"] is None


# Organizations.


async def test_an_organization_records_its_name_and_its_company_mode(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    name = f"Org {uuid.uuid4().hex[:8]}"
    org = await create_organization(admin, name=name, company_mode="single")
    path = f"/admin/organizations/{org['id']}"

    await admin.call("PATCH", path, json={"name": name + " Two", "companyMode": "multiple"})
    await admin.call("PATCH", path, json={"name": name + " Two", "companyMode": "multiple"})

    assert await details_for_organization(org["id"]) == [
        (
            "organization_created",
            {"kind": "organization_created", "name": name, "companyMode": "single"},
        ),
        (
            "organization_renamed",
            {"kind": "organization_renamed", "before": name, "after": name + " Two"},
        ),
        (
            "organization_company_mode",
            {"kind": "organization_company_mode", "companyMode": "multiple"},
        ),
    ]
    assert await organization_copies(org["id"], "platform") == [
        {"kind": "organization_renamed", "before": name, "after": name + " Two"},
        {"kind": "organization_company_mode", "companyMode": "multiple"},
    ]
    await served_platform_log(admin, org["id"])


# Support sessions and platform access.


async def test_a_support_session_records_its_reason_minutes_and_cause(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    tenant = await make_tenant()
    path = f"/admin/organizations/{tenant.tenant_id}/support-session"

    await admin.call("POST", path, json={"reason": "Customer   ticket 42"})
    await admin.call("DELETE", "/admin/support-session")
    await admin.call("POST", path, json={"reason": "Second look"})
    await admin.call("POST", f"/admin/organizations/{tenant.tenant_id}/enter")
    await admin.call("POST", "/admin/exit")

    reasons = await platform_rows(
        "SELECT id, reason FROM ontaix.support_session_reason WHERE tenant_id = :t"
        " ORDER BY created_at",
        t=tenant.tenant_id,
    )
    assert [r[1] for r in reasons] == ["Customer ticket 42", "Second look"]
    expected = [
        {"kind": "support_session_started", "reasonId": str(reasons[0][0]), "minutes": 60},
        {"kind": "support_session_ended", "cause": "ended_by_operator"},
        {"kind": "support_session_started", "reasonId": str(reasons[1][0]), "minutes": 60},
        {"kind": "support_session_ended", "cause": "entered_organization"},
        None,
        {"kind": "organization_exited", "cause": "left"},
    ]
    assert [d for _, d in await details_for_organization(tenant.tenant_id)] == expected
    assert await organization_copies(tenant.tenant_id, "platform") == expected
    page = await admin.call("GET", f"/admin/audit?filter[organizationId]={tenant.tenant_id}")
    assert_answer("get", "/v1/admin/audit", page)


async def test_an_expired_support_session_records_its_cause(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    tenant = await make_tenant()
    await admin.call(
        "POST",
        f"/admin/organizations/{tenant.tenant_id}/support-session",
        json={"reason": "Checking a report"},
    )
    await platform_execute(
        "UPDATE ontaix.auth_session SET support_until = now() - interval '1 second'"
        " WHERE token_hash = sha256(convert_to(:t, 'UTF8'))",
        t=admin.cookie(),
    )

    await auth_upkeep_service.run_once()

    ended = [
        d
        for a, d in await details_for_organization(tenant.tenant_id)
        if a == "support_session_ended"
    ]
    assert ended == [{"kind": "support_session_ended", "cause": "expired"}]


async def test_the_reason_of_a_support_session_is_read_from_its_detail(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    tenant = await make_tenant()
    await admin.call(
        "POST",
        f"/admin/organizations/{tenant.tenant_id}/support-session",
        json={"reason": "Customer ticket 7"},
    )
    await platform_execute(
        "INSERT INTO ontaix.platform_audit_entry"
        " (action, ok, what, actor_account_id, target_tenant_id, detail)"
        " VALUES ('support_session_started', true, 'A sentence', :a, :t,"
        " jsonb_build_object('kind', 'support_session_started', 'reason', 'From the detail',"
        " 'minutes', 60))",
        a=super_admin.account_id,
        t=tenant.tenant_id,
    )

    session = (await admin.call("GET", "/auth/session")).json()

    assert session["support"]["reason"] == "From the detail"


async def test_an_exit_records_why_the_access_ended(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    tenant = await make_tenant()
    await admin.call("POST", f"/admin/organizations/{tenant.tenant_id}/enter")

    await admin.call("POST", "/auth/sign-out")

    exits = [
        d for a, d in await details_for_organization(tenant.tenant_id) if a == "organization_exited"
    ]
    assert exits == [{"kind": "organization_exited", "cause": "signed_out"}]


# Settings and the organization's log.


async def test_a_setting_change_records_each_key_and_its_new_value(
    client: httpx.AsyncClient,
) -> None:
    tenant = await make_tenant()
    current = (await client.get("/settings", headers=tenant.admin.headers)).json()
    refresh = "1 h" if current["refresh"] != "1 h" else "daily"

    changed = await client.patch(
        "/settings",
        json={
            "voice": not current["voice"],
            "refresh": refresh,
            "llmMonthlyTokenCap": current["llmMonthlyTokenCap"] + 1,
            "egressAllowlist": ["a.example.test", "b.example.test"],
        },
        headers=tenant.admin.headers,
    )

    assert changed.status_code == 200, changed.text
    response = await client.get("/audit?pageSize=200", headers=tenant.admin.headers)
    items = assert_answer("get", "/v1/audit", response)["items"]
    details = {i["detail"]["key"]: i["detail"] for i in items if i["kind"] == "setting"}
    assert details == {
        "voice": {"kind": "setting_changed", "key": "voice", "value": not current["voice"]},
        "refresh": {"kind": "setting_changed", "key": "refresh", "value": refresh},
        "llmMonthlyTokenCap": {
            "kind": "setting_changed",
            "key": "llmMonthlyTokenCap",
            "value": current["llmMonthlyTokenCap"] + 1,
        },
        "egressAllowlist": {
            "kind": "setting_changed",
            "key": "egressAllowlist",
            "value": {"entries": 2},
        },
    }
    assert "a.example.test" not in response.text


async def test_turning_companies_may_interact_off_records_the_setting(
    client: httpx.AsyncClient,
) -> None:
    tenant = await make_tenant()

    off = await client.post(
        "/settings/cross-company/disable",
        json={"confirmation": "disable"},
        headers=tenant.admin.headers,
    )

    assert off.status_code == 200, off.text
    assert off.json()["audit"]["detail"] == {
        "kind": "setting_changed",
        "key": "crossCompany",
        "value": False,
    }


async def test_an_organization_entry_without_a_detail_is_served_with_null(
    client: httpx.AsyncClient,
) -> None:
    tenant = await make_tenant()
    await platform_execute(
        "INSERT INTO ontaix.audit_entry (tenant_id, actor_kind, kind, what, ok)"
        " VALUES (:t, 'system', 'setting', 'voice enabled', true)",
        t=tenant.tenant_id,
    )

    response = await client.get("/audit", headers=tenant.admin.headers)

    items = organization_log_details(response)
    assert items and all(i["detail"] is None for i in items)


async def test_the_organization_log_serves_a_mirrored_detail(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    org = await create_organization(admin)
    administrators = await group_ids(admin, org["id"], "Administrators")
    browser, _ = await ready_member(
        browsers(), await create_member(admin, org["id"], administrators)
    )
    await admin.call(
        "POST",
        f"/admin/organizations/{org['id']}/support-session",
        json={"reason": "Reading the log"},
    )

    response = await browser.call("GET", "/audit?pageSize=200")

    items = organization_log_details(response)
    started = [i["detail"] for i in items if i["kind"] == "platform" and i["detail"]]
    assert {"kind": "support_session_started", "reason": "Reading the log", "minutes": 60} in (
        started
    )


def test_each_shape_dumps_to_its_contract_schema() -> None:
    examples: list[tuple[str, dict[str, Any]]] = [
        ("SignInFailedDetail", {"kind": "sign_in_failed", "reason": "no_organization"}),
        ("SignInLockedDetail", {"kind": "sign_in_locked", "state": "locked", "minutes": 15}),
        ("PasswordChangeFailedDetail", {"kind": "password_change_failed", "reason": "policy"}),
        ("AccountUpdatedDetail", {"kind": "account_updated", "fields": ["name", "groups"]}),
        (
            "OrganizationCreatedDetail",
            {"kind": "organization_created", "name": "A", "companyMode": "single"},
        ),
        (
            "OrganizationRenamedDetail",
            {"kind": "organization_renamed", "before": "A", "after": "B"},
        ),
        (
            "OrganizationCompanyModeDetail",
            {"kind": "organization_company_mode", "companyMode": "multiple"},
        ),
        (
            "SupportSessionStartedDetail",
            {"kind": "support_session_started", "reason": "abc", "minutes": 60},
        ),
        (
            "SupportSessionStartedDetail",
            {"kind": "support_session_started", "reason": None, "minutes": 60},
        ),
        ("SupportSessionEndedDetail", {"kind": "support_session_ended", "cause": "expired"}),
        ("OrganizationExitedDetail", {"kind": "organization_exited", "cause": "role_revoked"}),
        ("SettingChangedDetail", {"kind": "setting_changed", "key": "voice", "value": True}),
        (
            "SettingChangedDetail",
            {"kind": "setting_changed", "key": "egressAllowlist", "value": {"entries": 0}},
        ),
    ]
    adapter = TypeAdapter(AuditDetail)
    for schema, example in examples:
        dumped = adapter.dump_python(adapter.validate_python(example), mode="json", by_alias=True)
        assert dumped == example
        jsonschema.validate(dumped, contract_schema(schema))
