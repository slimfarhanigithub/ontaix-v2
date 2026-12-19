"""Retention and concurrency of one-use authorization codes in the local gateway."""

from __future__ import annotations

import secrets
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from types import SimpleNamespace

import pytest

from app.repositories import authorization_code_repository
from app.repositories.authorization_code_repository import AuthorizationCodeRepository, PendingCode


def _pending(deadline: float) -> PendingCode:
    return PendingCode(
        client_id="trial-client",
        redirect_uri="https://example.test/return",
        code_challenge=secrets.token_urlsafe(32),
        resource="https://example.test/",
        scopes=(),
        expires_at=deadline,
    )


def test_the_store_does_not_keep_the_code_in_plaintext() -> None:
    store = AuthorizationCodeRepository()
    code = secrets.token_urlsafe(32)
    store.add(code, _pending(authorization_code_repository.time.time() + 60))
    stored_in_clear = code in repr(vars(store))
    assert not stored_in_clear


@pytest.mark.parametrize("operation", ["issue", "lookup"])
def test_store_removes_unclaimed_expired_codes_on_its_next_use(
    monkeypatch: pytest.MonkeyPatch, operation: str
) -> None:
    now = 100.0
    monkeypatch.setattr(authorization_code_repository, "time", SimpleNamespace(time=lambda: now))
    store = AuthorizationCodeRepository()
    live = secrets.token_urlsafe(32)
    store.add(live, _pending(now + 60))
    for delta in [7, 3, 5, 5]:
        store.add(secrets.token_urlsafe(32), _pending(now + delta))
    now += 7
    if operation == "issue":
        store.add(secrets.token_urlsafe(32), _pending(now + 1))
        remaining = len(store._codes)
        assert remaining == 2
    else:
        assert store.take("", client_id="trial-client") is None
        remaining = len(store._codes)
        assert remaining == 1
    assert store.take(live, client_id="trial-client") is not None


def test_only_one_concurrent_exchange_receives_the_approval() -> None:
    store = AuthorizationCodeRepository()
    code = secrets.token_urlsafe(32)
    store.add(code, _pending(authorization_code_repository.time.time() + 60))
    start = Barrier(8, timeout=10)

    def consume() -> bool:
        start.wait()
        return store.take(code, client_id="trial-client") is not None

    with ThreadPoolExecutor(max_workers=8) as pool:
        results = [pool.submit(consume) for _ in range(8)]
    assert sum(task.result() for task in results) == 1
