"""The areas of the rail a person opens, from the roles they hold.

Everyone opens Home, Inbox and Apps; each role adds its own areas; the person sees the union.
An area joins the rail only once it has a working page, so an area whose pages are not built
yet is absent for everyone, whatever the roles. A Member holds no role: with Home, Inbox and
Apps not built yet, a Member opens no area.

The roles of v1 map to the roles of the contract by name; `member` and `agent` are not roles
of the contract (a Member receives apps, an agent is not a person), so they open nothing.
"""

from __future__ import annotations

from collections.abc import Iterable
from typing import Literal

from app.models.storage.base import RoleName

Area = Literal[
    "home", "inbox", "workspaces", "catalog", "apps", "monitor", "governance", "admin_portal"
]
Role = Literal["administrator", "builder", "owner", "governor", "auditor"]

# The rail, top to bottom.
RAIL_ORDER: tuple[Area, ...] = (
    "home",
    "inbox",
    "workspaces",
    "catalog",
    "apps",
    "monitor",
    "governance",
    "admin_portal",
)
# What every signed-in person opens, roles or not.
EVERYONE_AREAS: frozenset[Area] = frozenset({"home", "inbox", "apps"})
# What each role adds. An Auditor reads Governance only; an Administrator runs the
# organization but does not govern it. A Governor opens Workspaces while approvals have no
# Inbox: the Model and Changes of an ontology, where a proposal is approved, live there.
ROLE_AREAS: dict[Role, frozenset[Area]] = {
    "builder": frozenset({"workspaces", "catalog", "monitor"}),
    "owner": frozenset({"workspaces", "catalog", "monitor", "governance"}),
    "governor": frozenset({"workspaces", "catalog", "monitor", "governance"}),
    "auditor": frozenset({"governance"}),
    "administrator": frozenset({"workspaces", "catalog", "monitor", "admin_portal"}),
}
# The areas with at least one working page in this build. Home, Inbox and Apps have none yet.
AREAS_WITH_A_PAGE: frozenset[Area] = frozenset(
    {"workspaces", "catalog", "monitor", "governance", "admin_portal"}
)
CONTRACT_ROLES: dict[RoleName, Role] = {
    RoleName.ADMINISTRATOR: "administrator",
    RoleName.BUILDER: "builder",
    RoleName.OWNER: "owner",
    RoleName.GOVERNOR: "governor",
    RoleName.AUDITOR: "auditor",
}


def contract_role(role: RoleName) -> Role | None:
    """The contract's name of a stored role, or None for `member` and `agent`."""
    return CONTRACT_ROLES.get(role)


def areas_of(roles: Iterable[RoleName]) -> list[Area]:
    """The areas the roles open that have a working page, in rail order, each once."""
    opened: set[Area] = set(EVERYONE_AREAS)
    for role in roles:
        name = contract_role(role)
        if name is not None:
            opened |= ROLE_AREAS[name]
    return [area for area in RAIL_ORDER if area in opened and area in AREAS_WITH_A_PAGE]
