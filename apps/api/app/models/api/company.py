"""Company DTOs: the v1 shape of an ontology, served by the deprecated company paths."""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Literal

from pydantic import Field

from app.models.api.base import ApiModel
from app.models.api.concept import Concept
from app.models.api.domain_product import DomainProduct
from app.models.api.proposal import Proposal
from app.utilities.language import Language


class CompanyCounts(ApiModel):
    concepts: int
    sources: int
    equivalences: int
    bound: int
    percent_bound: int
    domains_with_cells: int


class Company(ApiModel):
    id: uuid.UUID
    key: str
    name: str
    sub: str
    position: int
    is_home: bool
    # The root handle: the ontology's own id, the parent a draft names for a top-level concept.
    root_id: uuid.UUID
    # The model language: speech, extraction, expansion, drafts and export.
    language: Language
    domain_products: list[DomainProduct]
    counts: CompanyCounts
    dying_at: datetime | None = None


class CompanyCreate(ApiModel):
    name: str = Field(min_length=1, max_length=120)
    sub: str = Field(default="", max_length=200)
    # The v1 starter vocabulary is not carried: an ontology starts with no concept.
    start: Literal["one_cell"]
    language: Language = "en"


class CompanyLanguage(ApiModel):
    """`PATCH /companies/{company_id}/language`: the company's model language."""

    language: Language


class CompanyCreated(ApiModel):
    company: Company
    root: Concept
    proposals: list[Proposal]
