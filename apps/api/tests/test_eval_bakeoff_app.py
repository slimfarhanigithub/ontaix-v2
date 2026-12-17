"""The bake-off's own application: the in-process API its workspaces drive.

The workspaces call the API as dev users named by the `X-Ontaix-User` header, so the bake-off
must turn that header on itself; the test suite's fixtures turn it on for every other test.
"""

from __future__ import annotations

import argparse

import httpx
import pytest

from app.config import get_settings
from evals.teach_bakeoff import _app
from evals.teach_case import TeachCase
from evals.workspace import Workspace

CASE = TeachCase.model_validate(
    {
        "id": "existing-concept",
        "kind": "text",
        "company": "Our company",
        "input": ["The paint shop runs two booths."],
        "existing": [{"label": "Paint shop", "parent": "Our company"}],
        "expected": {"concepts": []},
    }
)


@pytest.mark.asyncio(loop_scope="session")
async def test_the_bakeoff_app_accepts_the_dev_users_its_workspaces_send(
    migrated_database: str, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("ONTAIX_DEV_IDENTITY_HEADER", raising=False)
    get_settings.cache_clear()
    try:
        app = _app(
            migrated_database,
            argparse.Namespace(timeout_seconds=None, speech_timeout_seconds=None),
        )
        transport = httpx.ASGITransport(app=app)
        async with httpx.AsyncClient(
            transport=transport, base_url="http://bakeoff/api/v1"
        ) as client:
            ws = Workspace(client, CASE)

            await ws.open()

            labels = set((await ws.labels()).values())
            assert "Paint shop" in labels
    finally:
        get_settings.cache_clear()
