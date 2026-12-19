"""The limits of a member's session in wave 0: it ends after 30 minutes without activity and
after 12 hours in all, whatever its activity.

The database clock decides expiry, so each case moves the session's own times back as they would
stand after the stated time, then makes a real call with the session's cookie.
"""

from __future__ import annotations

from collections.abc import Callable

from tests.auth_helpers import (
    create_member,
    create_organization,
    group_ids,
    platform_execute,
    platform_rows,
    ready_member,
    signed_in,
)
from tests.conftest import AccountFixture, Browser

WHERE_TOKEN = " WHERE token_hash = sha256(convert_to(:t, 'UTF8'))"


async def _member_session(browsers: Callable[[], Browser], super_admin: AccountFixture) -> Browser:
    admin = await signed_in(browsers(), super_admin)
    org = await create_organization(admin)
    member = await create_member(admin, org["id"], await group_ids(admin, org["id"], "Members"))
    browser, _ = await ready_member(browsers(), member)
    return browser


async def _age(browser: Browser, *, since_sign_in: str, since_last_call: str) -> None:
    """Set the session's times as they stand when it was opened `since_sign_in` ago and last
    used `since_last_call` ago, with the limits the session was issued with."""
    # Every expression of SET reads the row as it was, so the issued limits are kept.
    await platform_execute(
        "UPDATE ontaix.auth_session SET"
        " created_at = now() - CAST(:opened AS interval),"
        " absolute_expires_at = now() - CAST(:opened AS interval)"
        "  + (absolute_expires_at - created_at),"
        " last_seen_at = now() - CAST(:used AS interval),"
        " idle_expires_at = least("
        "  now() - CAST(:used AS interval) + (idle_expires_at - last_seen_at),"
        "  now() - CAST(:opened AS interval) + (absolute_expires_at - created_at))" + WHERE_TOKEN,
        t=browser.cookie(),
        opened=since_sign_in,
        used=since_last_call,
    )


async def _session_answer(browser: Browser) -> int:
    return (await browser.call("GET", "/auth/session")).status_code


# proves: US-007/C4
async def test_a_member_session_is_issued_with_30_minutes_idle_and_12_hours_in_all(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    browser = await _member_session(browsers, super_admin)

    rows = await platform_rows(
        "SELECT tenant_id IS NOT NULL, absolute_expires_at - created_at,"
        " idle_expires_at - last_seen_at FROM ontaix.auth_session" + WHERE_TOKEN,
        t=browser.cookie(),
    )

    ((in_organization, absolute, idle),) = rows
    assert in_organization
    # The row's times are taken a moment apart within one sign-in: a second of slack.
    assert 12 * 3600 - 1 < absolute.total_seconds() <= 12 * 3600
    assert 30 * 60 - 1 < idle.total_seconds() <= 30 * 60


# proves: US-007/C4
async def test_a_member_session_ends_after_30_minutes_without_activity_and_not_before(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    kept = await _member_session(browsers, super_admin)
    await _age(kept, since_sign_in="2 hours", since_last_call="29 minutes")
    assert await _session_answer(kept) == 200

    ended = await _member_session(browsers, super_admin)
    await _age(ended, since_sign_in="2 hours", since_last_call="31 minutes")
    response = await ended.call("GET", "/auth/session")
    assert response.status_code == 401
    assert "max-age=0" in response.headers.get("set-cookie", "").lower()
    assert await _session_answer(ended) == 401


# proves: US-007/C4
async def test_a_member_session_in_use_ends_12_hours_after_sign_in(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    kept = await _member_session(browsers, super_admin)
    await _age(kept, since_sign_in="11 hours 58 minutes", since_last_call="1 minute")
    assert await _session_answer(kept) == 200
    # A call slides the idle limit, never past 12 hours after sign-in.
    rows = await platform_rows(
        "SELECT idle_expires_at <= absolute_expires_at, absolute_expires_at - created_at"
        " FROM ontaix.auth_session" + WHERE_TOKEN,
        t=kept.cookie(),
    )
    assert rows[0][0] is True
    assert 12 * 3600 - 1 < rows[0][1].total_seconds() <= 12 * 3600

    ended = await _member_session(browsers, super_admin)
    await _age(ended, since_sign_in="12 hours 1 minute", since_last_call="1 minute")
    assert await _session_answer(ended) == 401
