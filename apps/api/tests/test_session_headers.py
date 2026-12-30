"""L-123. Browser credentials remain unambiguous across repeated ASGI fields."""

from __future__ import annotations

from collections.abc import Callable
from unittest.mock import patch

import httpx
import pytest

from app.auth import CSRF_HEADER, SESSION_COOKIE
from app.repositories import auth_session_repository
from tests.auth_helpers import (
    create_member,
    create_organization,
    group_ids,
    ready_member,
    signed_in,
)
from tests.conftest import TEST_ORIGIN, AccountFixture, Browser, TenantFixture, generated_password


def denied(response: httpx.Response, status: int = 403) -> None:
    assert response.status_code == status
    assert response.json()["code"] == ("csrf_failed" if status == 403 else "unauthorized")
    assert "set-cookie" not in response.headers


def cookie(browser: Browser) -> str:
    token = browser.cookie()
    assert token
    return SESSION_COOKIE + "=" + token


def csrf(browser: Browser) -> list[tuple[str, str]]:
    assert browser.csrf
    return [("Origin", TEST_ORIGIN), (CSRF_HEADER, browser.csrf)]


@pytest.mark.parametrize("separate", [False, True])
async def test_repeated_session_is_refused_before_lookup_or_rotation(
    browsers: Callable[[], Browser], super_admin: AccountFixture, separate: bool
) -> None:
    browser = await signed_in(browsers(), super_admin)
    c = cookie(browser)
    repeated = [("Cookie", c), ("cookie", c)] if separate else [("Cookie", f"{c}; pref=on; {c}")]
    headers = [*repeated, *csrf(browser)]
    with patch.object(
        auth_session_repository, "resolve", wraps=auth_session_repository.resolve
    ) as lookup:
        for path in ("/auth/session", "/admin/organizations", "/scene", "https://test/api/v2/me"):
            response = await browser.client.get(path, headers=headers)
            assert len(response.request.headers.get_list("cookie")) == len(repeated)
            denied(response, 401)
        denied(
            await browser.client.put(
                "/auth/session/organization",
                headers=headers,
                json={"organizationId": str(super_admin.account_id)},
            ),
            401,
        )
        denied(
            await browser.client.put(
                "/auth/password",
                headers=headers,
                json={"currentPassword": super_admin.password, "newPassword": generated_password()},
            ),
            401,
        )
        denied(
            await browser.client.post(
                "/auth/sign-in",
                json={"email": super_admin.email, "password": super_admin.password},
                headers=headers,
            )
        )
        denied(await browser.client.post("/auth/sign-out", headers=headers))
        assert lookup.call_count == 0
    assert cookie(browser) == c
    assert (await browser.call("GET", "/auth/session")).status_code == 200


async def test_a_repeated_cookie_never_chooses_between_two_live_sessions(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    first = await signed_in(browsers(), super_admin)
    second = await signed_in(browsers(), super_admin)
    assert cookie(first) != cookie(second)
    for a, b in [(first, second), (second, first)]:
        for pair in (
            f"{cookie(a)};{cookie(b)}",
            f"{cookie(a)}; {SESSION_COOKIE}=",
            f"{SESSION_COOKIE}=; {cookie(b)}",
            f"{cookie(a)}; {SESSION_COOKIE} = bad",
        ):
            denied(await a.client.get("/auth/session", headers={"Cookie": pair}), 401)
        assert (await a.call("GET", "/auth/session")).status_code == 200


async def test_ambiguous_cookie_cannot_fall_back_to_development_identity(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    assert (await client.get("/scene", headers=tenant.builder.headers)).status_code == 200
    repeated = f"{SESSION_COOKIE}=; {SESSION_COOKIE}=bad"
    denied(await client.get("/scene", headers={**tenant.builder.headers, "Cookie": repeated}), 401)


@pytest.mark.parametrize("extra", [TEST_ORIGIN, "https://other.invalid"])
async def test_repeated_origin_never_creates_a_session(
    browsers: Callable[[], Browser], super_admin: AccountFixture, extra: str
) -> None:
    browser = browsers()
    for order in [(TEST_ORIGIN, extra), (extra, TEST_ORIGIN)]:
        response = await browser.client.post(
            "/auth/sign-in",
            json={"email": super_admin.email, "password": super_admin.password},
            headers=[("Origin", order[0]), ("origin", order[1])],
        )
        denied(response)
        assert browser.cookie() is None


async def test_cookie_and_csrf_multiplicity_on_member_and_admin_writes(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    org = await create_organization(admin)
    member = await create_member(admin, org["id"], await group_ids(admin, org["id"], "Members"))
    browser, _ = await ready_member(browsers(), member)
    for actor, method, path, body in (
        (admin, "PATCH", f"/admin/organizations/{org['id']}", {"name": org["name"] + " New"}),
        (browser, "POST", "/companies", {"name": "Sample", "sub": "one line", "start": "one_cell"}),
        (admin, "POST", "/auth/sign-out", None),
    ):
        valid = csrf(actor)
        for key, value in valid:
            for alternative in (value, "different"):
                repeated = (key.lower(), alternative)
                for headers in ([*valid, repeated], [repeated, *valid]):
                    denied(await actor.client.request(method, path, headers=headers, json=body))
        denied(
            await actor.client.request(
                method,
                path,
                headers=[*valid, ("Cookie", cookie(actor)), ("cookie", cookie(actor))],
                json=body,
            ),
            403 if path == "/auth/sign-out" else 401,
        )
    for actor in (admin, browser):
        assert (await actor.call("GET", "/auth/session")).status_code == 200


async def test_split_fields_with_one_session_preserve_rotation_and_sign_out(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    browser = browsers()
    payload = {"email": super_admin.email, "password": super_admin.password}
    signed = await browser.client.post(
        "/auth/sign-in",
        json=payload,
        headers=[
            ("Origin", TEST_ORIGIN),
            ("Cookie", "theme=a"),
            ("Cookie", "theme=b"),
            (CSRF_HEADER, "unused"),
        ],
    )
    assert signed.status_code == 200
    before = cookie(browser)
    other = ("Cookie", "pref=one; pref=two; " + SESSION_COOKIE + "_extra=x")
    for headers in ([other, ("Cookie", before)], [("Cookie", before), other]):
        assert (await browser.client.get("/auth/session", headers=headers)).status_code == 200
    rotated = await browser.client.post(
        "/auth/sign-in", json=payload, headers=[other, ("Cookie", before), ("Origin", TEST_ORIGIN)]
    )
    assert rotated.status_code == 200 and cookie(browser) != before
    assert (
        await browsers().client.get("/auth/session", headers={"Cookie": before})
    ).status_code == 401
    browser.csrf = rotated.json()["csrfToken"]
    after = cookie(browser)
    assert (
        await browser.client.post(
            "/auth/sign-out", headers=[other, ("Cookie", after), *csrf(browser)]
        )
    ).status_code == 204
    for headers in ([], [("Cookie", after)]):
        result = await browsers().client.post("/auth/sign-out", headers=headers)
        assert result.status_code == 204 and "Max-Age=0" in result.headers["set-cookie"]
