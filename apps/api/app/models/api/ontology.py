"""Ontology DTOs (`/v2/ontologies`): the wave 0 part of the contract's `Ontology`."""

from __future__ import annotations

import uuid
from typing import Literal

from pydantic import Field

from app.models.api.base import ApiModel
from app.models.api.item import Item


class DomainProductSummary(ApiModel):
    id: uuid.UUID
    key: str
    name: str
    # The draft version: the domain product's revision.
    draft_version: int


class OntologyCounts(ApiModel):
    concepts: int
    relationships: int


class Ontology(ApiModel):
    item: Item
    domain_products: list[DomainProductSummary]
    counts: OntologyCounts


class OntologyStart(ApiModel):
    """An empty start. A start from an ontology file is an empty ontology followed by an
    ontology import of the file."""

    kind: Literal["empty"]


class FirstDomainProduct(ApiModel):
    """The domain product an ontology is created with, which is also a new domain of the
    organization. Its owners are not taken yet."""

    name: str = Field(min_length=1, max_length=120)


class OntologyCreate(ApiModel):
    """`POST /v2/workspaces/{workspace_id}/ontologies`."""

    name: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=4000)
    first_domain_product: FirstDomainProduct
    start: OntologyStart


class OntologyCreated(ApiModel):
    ontology: Ontology
    # A start from datasets runs discovery; wave 0 offers the empty start only.
    discovery_run_id: uuid.UUID | None
