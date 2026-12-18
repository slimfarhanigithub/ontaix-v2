"""The interface of the discovery and query engine. The API depends on this, never on a vendor's API.

An engine drafts: candidates for bindings, and SQL for a question. It never runs a query on behalf of a
caller of Ask, and nothing it returns is applied without our own checks and a person's approval.
"""

from __future__ import annotations

from typing import Protocol, runtime_checkable

from ontaix_engine.models.answerability import Answerability
from ontaix_engine.models.candidates import DiscoveryResult
from ontaix_engine.models.catalog import Catalog
from ontaix_engine.models.draft import DraftedQuery, DraftRefused
from ontaix_engine.models.health import EngineHealth
from ontaix_engine.models.scope import DiscoveryScope
from ontaix_engine.models.snapshot import EngineSnapshot


class EngineUnavailableError(RuntimeError):
    """The engine cannot serve the request now. Callers say so and keep the rest working."""


@runtime_checkable
class Engine(Protocol):
    """The five operations every engine implements."""

    name: str

    def discover(self, scope: DiscoveryScope) -> DiscoveryResult:
        """Candidates for bindings, joins and new concepts on the tables of the scope."""
        ...

    def draft_query(self, question: str, catalog: Catalog) -> DraftedQuery | DraftRefused:
        """SQL text for a question, the elements it used and a confidence, or a refusal."""
        ...

    def check_answerable(self, question: str, catalog: Catalog) -> Answerability:
        """Whether the catalog can answer the question, or the elements that are missing."""
        ...

    def snapshot(self) -> EngineSnapshot:
        """The engine's model, to be stored with a release."""
        ...

    def restore(self, snapshot: EngineSnapshot) -> None:
        """Put back a model taken by ``snapshot``."""
        ...

    def health(self) -> EngineHealth:
        """Whether the engine can serve requests now."""
        ...
