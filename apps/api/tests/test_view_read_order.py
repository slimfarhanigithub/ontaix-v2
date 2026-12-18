"""The view of an organization stays whole while another request adds an ontology with a domain
named by a person: whatever the view reads, a domain product it holds comes with its domain.

Each read of the view runs as its own statement, so a request that commits between two of them
is half seen. These tests commit a new ontology, with its new domain, right after one read of
the view and check that the reading request still answers."""

from __future__ import annotations

import types
import uuid
from collections.abc import Awaitable, Callable

import pytest

from app.repositories import (
    company_repository,
    concept_repository,
    domain_product_repository,
    tenant_domain_repository,
)
from app.services import ontology_view_service
from tests.conftest import AccountFixture, Browser
from tests.test_first_domain_product import _administrator_of_a_new_organization, _create

pytestmark = pytest.mark.asyncio(loop_scope="session")

V2 = "https://test/api/v2"
READS = {
    "domains": (tenant_domain_repository, "list_in_ring_order"),
    "ontologies": (company_repository, "list_for_tenant"),
    "domain products": (domain_product_repository, "list_for_tenant"),
    "concepts": (concept_repository, "list_for_tenant"),
}
PATHS = {
    "ontologies of a workspace": f"{V2}/ontologies?workspaceId={{workspace_id}}",
    "ontologies": f"{V2}/ontologies",
    "scene": "/scene",
}


# proves: FR-MOD-16 US-001/C7 [part]
@pytest.mark.parametrize("read", list(READS))
@pytest.mark.parametrize("page", list(PATHS))
async def test_a_read_survives_an_ontology_added_between_two_reads_of_the_view(
    browsers: Callable[[], Browser],
    super_admin: AccountFixture,
    monkeypatch: pytest.MonkeyPatch,
    read: str,
    page: str,
) -> None:
    admin, workspace_id = await _administrator_of_a_new_organization(browsers, super_admin)
    first = await _create(admin, workspace_id, "Plant", firstDomainProduct={"name": "Assets"})
    assert first.status_code == 201, first.text
    added: list[str] = []

    async def add_logistics() -> None:
        name = f"Flows {uuid.uuid4().hex[:6]}"
        added.append(name)
        second = await _create(admin, workspace_id, name, firstDomainProduct={"name": "Logistics"})
        assert second.status_code == 201, second.text

    module, function = READS[read]
    monkeypatch.setattr(
        ontology_view_service,
        module.__name__.rsplit(".", 1)[-1],
        _commit_after(module, function, added, add_logistics),
    )

    response = await admin.call("GET", PATHS[page].format(workspace_id=workspace_id))

    assert added, f"the {page} did not read the {read}"
    assert response.status_code == 200, response.text
    body = response.json()
    holders = body["companies"] if page == "scene" else body["items"]
    names = {p["name"] for h in holders for p in h["domainProducts"]}
    assert "Assets" in names
    assert names <= {"Assets", "Logistics"}


def _commit_after(
    module: types.ModuleType,
    function: str,
    added: list[str],
    commit: Callable[[], Awaitable[None]],
) -> types.SimpleNamespace:
    """The repository module as the view sees it: its `function` reads, then, the first time,
    lets another request commit before the view goes on."""
    original = getattr(module, function)

    async def read_then_commit(*args: object, **kwargs: object) -> object:
        result = await original(*args, **kwargs)
        if not added:
            await commit()
        return result

    proxy = types.SimpleNamespace(**{n: getattr(module, n) for n in dir(module)})
    setattr(proxy, function, read_then_commit)
    return proxy
