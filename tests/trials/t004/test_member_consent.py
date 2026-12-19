"""T-004 joins real cookie sessions to the gateway service without a public endpoint."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable
from contextlib import closing
from pathlib import Path

import pytest
from member_session import gateway
from tests.auth_helpers import (
    change_password,
    create_member,
    create_organization,
    platform_execute,
    ready_member,
    signed_in,
)
from tests.conftest import AccountFixture, Browser
from tests.test_auth_endpoints import TIMEOUTS
from tests.test_memberships import choose, member_of_two


def records(path: Path) -> list[dict]:
    with closing(sqlite3.connect(path)) as db:
        return [json.loads(row[0]) for row in db.execute("SELECT decision FROM decisions")]


@pytest.mark.parametrize("decision", ["approve", "refuse"])
async def test_member_decision_and_one_use_code(
    browsers: Callable[[], Browser], super_admin: AccountFixture, tmp_path: Path, decision: str
) -> None:
    admin = await signed_in(browsers(), super_admin)
    org = await create_organization(admin)
    member = await create_member(admin, org["id"])
    browser = await signed_in(browsers(), member)
    journal = tmp_path / "decisions.db"
    with gateway(journal, org["id"], member.user_id) as send:
        # Even the designated member must complete the first password change.
        assert await send("begin", browser) == "blocked"
        await change_password(browser, member)
        assert await send("begin", browser) == "prompt"
        assert records(journal) == []
        outcome = await send(decision, browser)
        assert outcome == ("verified" if decision == "approve" else "refused")
        assert await send("approve", browser) == "blocked"
    (entry,) = records(journal)
    assert entry["person_id"] == str(member.user_id)
    assert entry["organization_id"] == org["id"]
    assert entry["approved"] is (decision == "approve")
    assert entry["scopes"] == ["read"]


@pytest.mark.parametrize(
    "change",
    ["second_session", "sign_out", "new_login", "disable", "csrf", "wrong_csrf", *TIMEOUTS],
)
async def test_an_open_prompt_tracks_the_original_session(
    browsers: Callable[[], Browser], super_admin: AccountFixture, tmp_path: Path, change: str
) -> None:
    admin = await signed_in(browsers(), super_admin)
    org = await create_organization(admin)
    browser, member = await ready_member(browsers(), await create_member(admin, org["id"]))
    journal = tmp_path / "decisions.db"
    with gateway(journal, org["id"], member.user_id) as send:
        assert await send("begin", browser) == "prompt"
        deciding = browser
        if change == "second_session":
            deciding = await signed_in(browsers(), member)
        elif change == "disable":
            result = await admin.call(
                "POST", f"/admin/organizations/{org['id']}/users/{member.user_id}/disable"
            )
            assert result.status_code == 200 and result.json()["status"] == "disabled"
        elif change in TIMEOUTS:
            await platform_execute(
                f"UPDATE ontaix.auth_session SET {TIMEOUTS[change]}"
                " WHERE account_id = :account AND ended_at IS NULL",
                account=member.account_id,
            )
        elif change == "csrf":
            browser.csrf = None
        elif change == "wrong_csrf":
            assert admin.csrf is not None
            browser.csrf = admin.csrf
        else:
            if change == "sign_out":
                # Keep the original credentials to prove server revocation, even on replay.
                deciding = browsers()
                deciding.client.cookies.update(browser.client.cookies)
                deciding.csrf = browser.csrf
                assert deciding.cookie() is not None
            assert (await browser.call("POST", "/auth/sign-out")).status_code == 204
            if change == "new_login":
                await signed_in(browser, member)
        assert await send("approve", deciding) == "blocked"
        assert await send("approve", browser) == "blocked"
        if change in {"second_session", "new_login"}:
            assert await send("begin", deciding) == "prompt"
        else:
            assert await send("begin", deciding) == "blocked"
    assert records(journal) == []


async def test_one_account_cannot_carry_consent_across_organizations(
    browsers: Callable[[], Browser], super_admin: AccountFixture, tmp_path: Path
) -> None:
    admin, member, first, second = await member_of_two(browsers, super_admin)
    browser, _ = await ready_member(browsers(), member)
    journal = tmp_path / "decisions.db"
    with gateway(journal, first["id"], member.user_id) as send:
        assert await send("begin", admin) == "blocked"
        assert await send("begin", browsers()) == "blocked"
        assert await send("begin", browser) == "blocked"
        assert (await choose(browser, first["id"])).status_code == 200
        assert await send("begin", browser) == "prompt"
        assert (await choose(browser, second["id"])).status_code == 200
        assert await send("approve", browser) == "blocked"
        assert await send("begin", browser) == "blocked"
    assert records(journal) == []


async def test_sign_in_alone_does_not_authorize_an_agent(
    browsers: Callable[[], Browser], super_admin: AccountFixture, tmp_path: Path
) -> None:
    admin = await signed_in(browsers(), super_admin)
    org = await create_organization(admin)
    browser, member = await ready_member(browsers(), await create_member(admin, org["id"]))
    other, _ = await ready_member(browsers(), await create_member(admin, org["id"]))
    journal = tmp_path / "decisions.db"
    with gateway(journal, org["id"], member.user_id) as send:
        assert await send("begin", other) == "blocked"
        assert await send("other_client", browser) == "blocked"
        assert await send("wider_scope", browser) == "blocked"
        assert await send("begin", browser) == "prompt"
        assert await send("revoke", browser) == "revoked"
        assert await send("approve", browser) == "blocked"
        assert await send("begin", browser) == "blocked"
    assert records(journal) == []
