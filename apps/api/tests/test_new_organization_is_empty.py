"""A new organization starts empty: it receives no domain from the nine v1 domain templates."""

from __future__ import annotations

from collections.abc import Callable

import pytest

from tests.auth_helpers import (
    create_member,
    create_organization,
    group_ids,
    platform_rows,
    ready_member,
    signed_in,
)
from tests.conftest import AccountFixture, Browser


# proves: US-001/C7
@pytest.mark.xfail(
    strict=True,
    reason="an ontology needs one domain product until its creation names the first one",
)
@pytest.mark.asyncio(loop_scope="session")
async def test_a_new_organization_holds_no_domain(
    browsers: Callable[[], Browser], super_admin: AccountFixture
) -> None:
    admin = await signed_in(browsers(), super_admin)
    organization = await create_organization(admin)
    member = await create_member(
        admin, organization["id"], await group_ids(admin, organization["id"], "Members")
    )
    browser, _ = await ready_member(browsers(), member)

    domains = await browser.call("GET", "/domains")

    assert domains.status_code == 200, domains.text
    assert domains.json() == []
    stored = await platform_rows(
        "SELECT count(*) AS n FROM ontaix.tenant_domain WHERE tenant_id = :tenant_id",
        tenant_id=organization["id"],
    )
    assert stored[0].n == 0
