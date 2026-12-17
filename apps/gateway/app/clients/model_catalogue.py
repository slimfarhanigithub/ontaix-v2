"""The read port of the gateway onto the Live releases of the model.

The gateway never holds the model. Wave 4 connects this port to the API, which reads the Live
release through the policy engine. Until a catalogue is connected, every read tool answers that
it cannot reach one, with the refusal reason `unavailable`.
"""

from __future__ import annotations

import logging
from typing import Protocol

from app.models.catalogue.concept import Concept
from app.models.catalogue.concept_summary import ConceptSummary
from app.models.catalogue.metric_summary import MetricSummary

logger = logging.getLogger(__name__)


class CatalogueUnavailableError(Exception):
    """No catalogue of the model is connected to this gateway."""


class ModelCatalogue(Protocol):
    """What the read tools need from the Live releases of an organization."""

    async def search_concepts(
        self, organization_id: str, query: str, limit: int
    ) -> list[ConceptSummary]: ...

    async def get_concept(self, organization_id: str, concept_id: str) -> Concept | None: ...

    async def list_metrics(
        self, organization_id: str, concept_id: str | None
    ) -> list[MetricSummary]: ...


class NoModelCatalogue:
    """The catalogue of a gateway that is connected to no model: every read says so."""

    async def search_concepts(
        self, organization_id: str, query: str, limit: int
    ) -> list[ConceptSummary]:
        raise CatalogueUnavailableError

    async def get_concept(self, organization_id: str, concept_id: str) -> Concept | None:
        raise CatalogueUnavailableError

    async def list_metrics(
        self, organization_id: str, concept_id: str | None
    ) -> list[MetricSummary]:
        raise CatalogueUnavailableError
