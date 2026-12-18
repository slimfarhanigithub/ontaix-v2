"""The areas of the rail each role opens, with only the areas that have a working page."""

from __future__ import annotations

import pytest

from app.models.storage.base import RoleName
from app.utilities.areas import RAIL_ORDER, areas_of, contract_role


# proves: US-001/C1 [part]
@pytest.mark.parametrize(
    ("role", "areas"),
    [
        (RoleName.BUILDER, ["workspaces", "catalog", "monitor"]),
        (RoleName.OWNER, ["workspaces", "catalog", "monitor", "governance"]),
        (RoleName.GOVERNOR, ["workspaces", "catalog", "monitor", "governance"]),
        (RoleName.AUDITOR, ["governance"]),
        (RoleName.ADMINISTRATOR, ["workspaces", "catalog", "monitor", "admin_portal"]),
    ],
)
def test_each_role_opens_its_areas_that_have_a_page(role: RoleName, areas: list[str]) -> None:
    assert areas_of([role]) == areas


# proves: US-001/C1 [part]
def test_a_member_opens_no_area_while_home_inbox_and_apps_have_no_page() -> None:
    assert areas_of([RoleName.MEMBER]) == []
    assert areas_of([]) == []


def test_an_agent_role_opens_nothing_and_is_no_role_of_the_contract() -> None:
    assert areas_of([RoleName.AGENT]) == []
    assert contract_role(RoleName.AGENT) is None
    assert contract_role(RoleName.MEMBER) is None


# proves: US-001/C1 [part]
def test_several_roles_open_the_union_in_rail_order_each_once() -> None:
    opened = areas_of([RoleName.AUDITOR, RoleName.ADMINISTRATOR, RoleName.BUILDER])
    assert opened == ["workspaces", "catalog", "monitor", "governance", "admin_portal"]
    assert opened == [a for a in RAIL_ORDER if a in opened]


def test_no_role_opens_home_inbox_or_apps_before_they_have_a_page() -> None:
    every_role = list(RoleName)
    assert not {"home", "inbox", "apps"} & set(areas_of(every_role))


def test_the_contract_names_of_the_stored_roles() -> None:
    assert {r: contract_role(r) for r in RoleName} == {
        RoleName.ADMINISTRATOR: "administrator",
        RoleName.BUILDER: "builder",
        RoleName.OWNER: "owner",
        RoleName.GOVERNOR: "governor",
        RoleName.AUDITOR: "auditor",
        RoleName.MEMBER: None,
        RoleName.AGENT: None,
    }
