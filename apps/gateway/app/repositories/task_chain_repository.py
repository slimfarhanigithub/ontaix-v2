"""Short-lived, single-use task parents for the single-process T-004 trial."""

from __future__ import annotations

import secrets
from dataclasses import dataclass
from threading import Lock
from time import monotonic
from typing import Any

import httpx

from app.models.agents.ontaix_agent import OntaixAgent
from app.models.agents.outside_agent import OutsideAgent
from app.models.auth.caller import Caller
from app.models.auth.registered_client import RegisteredClient

CHAIN_METADATA_KEY = "ontaixChain"
PARENT_METADATA_KEY = "ontaixParent"
MAX_CHAIN_DEPTH = 3
TRIAL_PENDING_LIMIT = 256
TRIAL_RETURN_SECONDS = 120


class ChainRefused(Exception):
    """The gateway cannot establish a valid continuation of the task."""


@dataclass
class _Parent:
    receiver: str
    client: RegisteredClient
    chain: tuple[str, ...]
    allowed_tools: tuple[str, ...]
    version: str
    expires_at: float
    task_id: str | None = None


def loopback(url: str) -> bool:
    """Only numeric loopback addresses can participate in this trial extension."""
    try:
        address = httpx.URL(url)
    except httpx.InvalidURL:
        return False
    return address.scheme in {"http", "https"} and address.host in {"127.0.0.1", "::1"}


def append_sender(chain: tuple[str, ...], sender: str, receiver: str | None) -> tuple[str, ...]:
    """Append the authenticated sender before checking the depth and loops (D-184)."""
    chain = (*chain, sender)
    if (
        len(chain) > MAX_CHAIN_DEPTH
        or any(not isinstance(item, str) or not item for item in chain)
        or len(set(chain)) != len(chain)
        or receiver in chain
    ):
        raise ChainRefused
    return chain


class TaskChainRepository:
    """Resolve approved callback identities and consume a parent exactly once."""

    def __init__(
        self,
        clients: list[RegisteredClient],
        agents: list[OntaixAgent],
        receivers: list[OutsideAgent],
        public_url: str,
    ) -> None:
        self._pending: dict[str, _Parent] = {}
        self._lock = Lock()
        self._callbacks = {c.client_id: c for c in clients if c.callback_only}
        linked = [r for r in receivers if r.callback_client_id is not None]
        if len({r.name for r in receivers}) != len(receivers):
            raise ValueError("An approved receiver name must be unique.")
        if (
            len(linked) != len(self._callbacks)
            or {r.callback_client_id for r in linked} != self._callbacks.keys()
        ):
            raise ValueError("A return client must have exactly one approved receiver.")
        for receiver in linked:
            callback = self._callbacks[receiver.callback_client_id or ""]
            if not loopback(public_url) or not loopback(receiver.card_url):
                raise ValueError("Task returns are available only on loopback.")
            if sum(c.agent_id == callback.agent_id for c in [*clients, *agents]) != 1:
                raise ValueError("A return identity must be distinct from every other agent.")
            if any(
                agent.organization_id != callback.organization_id
                for agent in agents
                if receiver.name in agent.task_receivers
                or agent.agent_id in callback.task_receivers
            ):
                raise ValueError("The return identity must belong to the same organization.")

    def reserve(
        self,
        receiver: OutsideAgent,
        sender: OntaixAgent,
        chain: tuple[str, ...],
        tools: tuple[str, ...],
        version: str,
    ) -> str:
        client = self._callbacks.get(receiver.callback_client_id or "")
        if (
            client is None
            or client.organization_id != sender.organization_id
            or client.agent_id in chain
        ):
            raise ChainRefused
        with self._lock:
            now = self._prune()
            if len(self._pending) >= TRIAL_PENDING_LIMIT:
                raise ChainRefused
            parent = secrets.token_urlsafe(24)
            self._pending[parent] = _Parent(
                receiver.name, client, chain, tools, version, now + TRIAL_RETURN_SECONDS
            )
            return parent

    def accept(
        self, sender: Caller, receiver_id: str, metadata: dict[str, Any]
    ) -> tuple[tuple[str, ...], Caller]:
        """Only independent callers may start a root. Returns must echo both fields exactly."""
        asserted = metadata.get(CHAIN_METADATA_KEY, [])
        if sender.client_id not in self._callbacks:
            if asserted != [] or PARENT_METADATA_KEY in metadata:
                raise ChainRefused
            return append_sender((), sender.agent_id, receiver_id), sender
        parent = metadata.get(PARENT_METADATA_KEY)
        if not isinstance(parent, str):
            raise ChainRefused
        with self._lock:
            self._prune()
            record = self._pending.get(parent)
            if (
                record is None
                or record.task_id is None
                or sender.client_id != record.client.client_id
                or sender.agent_id != record.client.agent_id
                or sender.organization_id != record.client.organization_id
                or asserted != list(record.chain)
            ):
                raise ChainRefused
            chain = append_sender(record.chain, sender.agent_id, receiver_id)
            del self._pending[parent]
        return chain, sender.model_copy(
            update={
                "allowed_tools": tuple(
                    tool for tool in sender.allowed_tools if tool in record.allowed_tools
                ),
                "contract_version": f"{record.version}&{sender.contract_version}",
            }
        )

    def attach(self, parent: str, task_id: str) -> None:
        """Remember a pending task for later cancellation or a terminal status update."""
        with self._lock:
            self._prune()
            record = self._pending.get(parent)
            if record is None:
                return
            for key, other in self._pending.items():
                if other.receiver == record.receiver and other.task_id == task_id:
                    del self._pending[key]
                    raise ChainRefused
            record.task_id = task_id

    def discard(self, parent: str) -> None:
        with self._lock:
            self._pending.pop(parent, None)

    def close_task(self, receiver: str, task_id: str) -> None:
        with self._lock:
            self._prune()
            for parent, record in self._pending.items():
                if (record.receiver, record.task_id) == (receiver, task_id):
                    del self._pending[parent]
                    return

    def _prune(self) -> float:
        now = monotonic()
        for parent, record in list(self._pending.items()):
            if record.expires_at <= now:
                del self._pending[parent]
        return now
